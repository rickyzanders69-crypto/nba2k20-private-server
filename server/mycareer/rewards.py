"""Private VC ledger with verified game rewards and explicit operator test grants.

Not an NBA2K20 protocol handler or an in-game balance writer.
"""
import json
from contextlib import closing
from pathlib import Path
import re
import sqlite3


def load_reward_policy(path):
    with Path(path).open('rb') as incoming:
        raw = incoming.read(4097)
    if len(raw) > 4096:
        raise ValueError('reward policy exceeds bound')
    policy = json.loads(raw)
    if not isinstance(policy, dict) or set(policy) != {'completed_nba_game_vc'}:
        raise ValueError('unexpected reward policy')
    amount = policy['completed_nba_game_vc']
    if type(amount) is not int or not 0 <= amount <= 1000000:
        raise ValueError('invalid game reward')
    return amount


class CareerRewardLedger:
    def __init__(self, database, *, game_reward_vc):
        if type(game_reward_vc) is not int or not 0 <= game_reward_vc <= 1000000:
            raise ValueError('invalid game reward')
        self.database = Path(database)
        self.database.parent.mkdir(parents=True, exist_ok=True)
        self.game_reward_vc = game_reward_vc
        with closing(self._connect()) as connection:
            connection.execute('''CREATE TABLE IF NOT EXISTS game_rewards (
                account TEXT NOT NULL, career TEXT NOT NULL, season TEXT NOT NULL,
                scheduled_game TEXT NOT NULL, amount INTEGER NOT NULL CHECK(amount >= 0),
                PRIMARY KEY(account, career, season, scheduled_game))''')
            connection.execute('''CREATE TABLE IF NOT EXISTS test_grants (
                operation TEXT PRIMARY KEY, account TEXT NOT NULL,
                amount INTEGER NOT NULL CHECK(amount > 0 AND amount <= 1000000))''')
            connection.execute('''CREATE TABLE IF NOT EXISTS attribute_purchases (
                account TEXT NOT NULL, career TEXT NOT NULL, digest TEXT NOT NULL,
                amount INTEGER NOT NULL CHECK(amount > 0), changes TEXT NOT NULL,
                PRIMARY KEY(account,career,digest))''')
            connection.execute('''CREATE TABLE IF NOT EXISTS store_purchases (
                account TEXT NOT NULL, digest TEXT NOT NULL,
                amount INTEGER NOT NULL CHECK(amount >= 0), items TEXT NOT NULL,
                PRIMARY KEY(account,digest))''')
            connection.execute('''CREATE TABLE IF NOT EXISTS consumable_transactions (
                account TEXT NOT NULL, operation TEXT NOT NULL, payload TEXT NOT NULL,
                amount INTEGER NOT NULL CHECK(amount >= 0),
                PRIMARY KEY(account,operation))''')
            connection.commit()

    def _connect(self):
        connection = sqlite3.connect(self.database, timeout=10)
        connection.execute('PRAGMA synchronous=FULL')
        return connection

    @staticmethod
    def _identifier(value):
        if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,96}', value):
            raise ValueError('invalid canonical identity')
        return value

    def balance(self, account):
        account = self._identifier(account)
        with closing(self._connect()) as connection:
            return self._balance(connection, account)

    @staticmethod
    def _balance(connection, account):
        return connection.execute('''SELECT COALESCE(SUM(amount),0) FROM (
            SELECT amount FROM game_rewards WHERE account=? UNION ALL
            SELECT amount FROM test_grants WHERE account=? UNION ALL
            SELECT -amount FROM attribute_purchases WHERE account=? UNION ALL
            SELECT -amount FROM store_purchases WHERE account=? UNION ALL
            SELECT -amount FROM consumable_transactions WHERE account=?)''',
                                  (account, account, account, account, account)).fetchone()[0]

    def grant_test_vc(self, *, account, operation, amount):
        """Operator-only test funds; no HTTP route and no fabricated game result."""
        account, operation = self._identifier(account), self._identifier(operation)
        if type(amount) is not int or not 1 <= amount <= 1000000:
            raise ValueError('invalid test grant amount')
        with closing(self._connect()) as connection:
            try:
                connection.execute('BEGIN IMMEDIATE')
                previous = connection.execute('SELECT account,amount FROM test_grants WHERE operation=?',
                                              (operation,)).fetchone()
                if previous is not None and previous != (account, amount):
                    raise ValueError('test grant operation already used')
                if previous is None:
                    connection.execute('INSERT INTO test_grants VALUES (?,?,?)', (operation, account, amount))
                balance = self._balance(connection, account)
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
        with closing(self._connect()) as connection:
            verified = connection.execute('SELECT account,amount FROM test_grants WHERE operation=?',
                                          (operation,)).fetchone()
        if verified != (account, amount):
            raise OSError('test grant readback failed')
        return {'credited_vc': amount if previous is None else 0,
                'duplicate': previous is not None, 'balance_vc': balance}

    def credit_completed_game(self, *, account, career, season, scheduled_game,
                              competition, completion_verified):
        # The protocol adapter must authenticate account ownership and derive a
        # stable schedule identity from verified results, never a caller nonce.
        if completion_verified is not True or competition not in ('nba_regular', 'nba_playoffs'):
            raise ValueError('verified completed NBA game required')
        identity = tuple(self._identifier(v) for v in (account, career, season, scheduled_game))
        connection = self._connect()
        try:
            connection.execute('BEGIN IMMEDIATE')
            existing = connection.execute('''SELECT amount FROM game_rewards WHERE
                account=? AND career=? AND season=? AND scheduled_game=?''', identity).fetchone()
            if existing is None:
                connection.execute('INSERT INTO game_rewards VALUES (?,?,?,?,?)',
                                   identity + (self.game_reward_vc,))
                credited = self.game_reward_vc
            else:
                credited = 0
            balance = self._balance(connection, account)
            connection.commit()
            return {'credited_vc': credited, 'duplicate': existing is not None, 'balance_vc': balance}
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()
