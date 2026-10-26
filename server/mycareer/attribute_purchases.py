"""Atomic local purchases using server-verified build limits.

No native HTTP adapter here: callers must authenticate the selected career and
obtain legal caps independently of a purchase request. Never seed caps from
client-supplied target levels. VC debits and attribute levels share one database.
"""
from contextlib import closing
import hashlib
import json

from server.mycareer.pricing import VC_PER_POINT


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'))


class AttributePurchases:
    def __init__(self, ledger):
        self.ledger = ledger
        with closing(ledger._connect()) as connection:
            connection.execute('''CREATE TABLE IF NOT EXISTS attribute_contracts (
                account TEXT NOT NULL, career TEXT NOT NULL, seed TEXT NOT NULL,
                PRIMARY KEY(account,career))''')
            connection.execute('''CREATE TABLE IF NOT EXISTS attribute_levels (
                account TEXT NOT NULL, career TEXT NOT NULL, attribute INTEGER NOT NULL,
                level INTEGER NOT NULL CHECK(level >= 0),
                cap INTEGER NOT NULL CHECK(cap >= level AND cap <= 75),
                PRIMARY KEY(account,career,attribute))''')
            connection.commit()

    def initialize_verified_career(self, *, account, career, attributes):
        """Internal bootstrap only; exact immutable seed retries preserve upgrades."""
        account, career = self.ledger._identifier(account), self.ledger._identifier(career)
        if not isinstance(attributes, dict) or not 1 <= len(attributes) <= 24:
            raise ValueError('invalid verified attributes')
        rows = []
        for name, pair in attributes.items():
            if type(name) is not int or not 1 <= name <= 0xffffffff or not isinstance(pair, tuple) or len(pair) != 2:
                raise ValueError('invalid verified attribute')
            level, cap = pair
            if type(level) is not int or type(cap) is not int or not 0 <= level <= cap <= 75:
                raise ValueError('invalid verified attribute limits')
            rows.append((name, level, cap))
        rows.sort()
        seed = canonical(rows)
        with closing(self.ledger._connect()) as connection:
            try:
                connection.execute('BEGIN IMMEDIATE')
                existing = connection.execute('SELECT seed FROM attribute_contracts WHERE account=? AND career=?',
                                              (account, career)).fetchone()
                if existing is None:
                    connection.execute('INSERT INTO attribute_contracts VALUES (?,?,?)', (account, career, seed))
                    connection.executemany('INSERT INTO attribute_levels VALUES (?,?,?,?,?)',
                                           [(account, career, *row) for row in rows])
                elif existing != (seed,):
                    raise ValueError('career already has different verified limits')
                connection.commit()
            except BaseException:
                connection.rollback()
                raise

    def purchase(self, *, account, career, changes):
        account, career = self.ledger._identifier(account), self.ledger._identifier(career)
        if not isinstance(changes, (list, tuple)) or not 1 <= len(changes) <= 24:
            raise ValueError('invalid attribute changes')
        rows = []
        for change in changes:
            if not isinstance(change, tuple) or len(change) != 3 or any(type(v) is not int for v in change):
                raise ValueError('invalid attribute transition')
            name, previous, target = change
            if not 1 <= name <= 0xffffffff or not 0 <= previous < target <= 75:
                raise ValueError('invalid attribute transition')
            rows.append(change)
        rows.sort()
        if len({row[0] for row in rows}) != len(rows):
            raise ValueError('duplicate attribute transition')
        encoded = canonical(rows)
        digest = hashlib.sha256(encoded.encode()).hexdigest()
        charge = sum(target-previous for _, previous, target in rows)*VC_PER_POINT
        with closing(self.ledger._connect()) as connection:
            try:
                connection.execute('BEGIN IMMEDIATE')
                existing = connection.execute('''SELECT amount,changes FROM attribute_purchases
                    WHERE account=? AND career=? AND digest=?''', (account, career, digest)).fetchone()
                if existing is not None and existing != (charge, encoded):
                    raise OSError('purchase receipt mismatch')
                for name, previous, target in rows:
                    state = connection.execute('''SELECT level,cap FROM attribute_levels
                        WHERE account=? AND career=? AND attribute=?''', (account, career, name)).fetchone()
                    if state is None or target > state[1]:
                        raise ValueError('attribute is not registered or exceeds build cap')
                    if state[0] != (target if existing is not None else previous):
                        raise ValueError('stale attribute transition')
                balance = self.ledger._balance(connection, account)
                if existing is None:
                    if balance < charge:
                        raise ValueError('insufficient VC')
                    connection.execute('INSERT INTO attribute_purchases VALUES (?,?,?,?,?)',
                                       (account, career, digest, charge, encoded))
                    connection.executemany('''UPDATE attribute_levels SET level=?
                        WHERE account=? AND career=? AND attribute=?''',
                                           [(target, account, career, name) for name, _, target in rows])
                    balance -= charge
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
        # A new connection verifies the receipt and levels before any adapter
        # may acknowledge SUCCESS. Failure here is safely retryable, not refunded.
        with closing(self.ledger._connect()) as connection:
            verified = connection.execute('''SELECT amount,changes FROM attribute_purchases
                WHERE account=? AND career=? AND digest=?''', (account, career, digest)).fetchone()
            if verified != (charge, encoded):
                raise OSError('purchase receipt readback failed')
            for name, _, target in rows:
                state = connection.execute('''SELECT level FROM attribute_levels
                    WHERE account=? AND career=? AND attribute=?''', (account, career, name)).fetchone()
                if state is None or state[0] != target:
                    raise OSError('purchased attribute readback failed')
        return {'charged_vc': charge if existing is None else 0, 'duplicate': existing is not None,
                'balance_vc': balance, 'changes': rows}

    def levels(self, *, account, career):
        account, career = self.ledger._identifier(account), self.ledger._identifier(career)
        with closing(self.ledger._connect()) as connection:
            return dict(connection.execute('''SELECT attribute,level FROM attribute_levels
                WHERE account=? AND career=? ORDER BY attribute''', (account, career)))
