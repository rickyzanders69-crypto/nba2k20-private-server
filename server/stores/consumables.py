"""Durable consumable quantities; deliberately separate from permanent ownership.

The caller must authenticate the account and supply a stable, verified operation
identity. This storage layer does not expose an HTTP endpoint or invent native
transaction identities. Different purchases of the same pack must have different
operations; transport retries must reuse the same operation.
"""
from contextlib import closing
import json
from types import MappingProxyType


class ConsumableInventory:
    def __init__(self, ledger, products, *, maximum=999):
        if type(maximum) is not int or not 1 <= maximum <= 100000:
            raise ValueError('invalid consumable limit')
        if not isinstance(products, dict) or not 1 <= len(products) <= 64:
            raise ValueError('invalid consumable catalog')
        reviewed = {}
        for identity, definition in products.items():
            if type(identity) is not int or not 0 < identity < 2**32:
                raise ValueError('invalid consumable identity')
            if not isinstance(definition, tuple) or len(definition) != 3:
                raise ValueError('invalid consumable definition')
            slot, units, price = definition
            ledger._identifier(slot)
            if type(units) is not int or not 1 <= units <= maximum:
                raise ValueError('invalid pack quantity')
            if type(price) is not int or not 0 <= price <= 1000000:
                raise ValueError('invalid consumable price')
            reviewed[identity] = definition
        self.ledger, self.maximum = ledger, maximum
        self.products = MappingProxyType(reviewed)
        self.slots = frozenset(value[0] for value in reviewed.values())
        with closing(ledger._connect()) as db:
            db.execute('''CREATE TABLE IF NOT EXISTS consumable_counts (
                account TEXT NOT NULL, slot TEXT NOT NULL,
                quantity INTEGER NOT NULL CHECK(quantity >= 0),
                PRIMARY KEY(account,slot))''')
            db.commit()

    def quantities(self, *, account):
        account = self.ledger._identifier(account)
        with closing(self.ledger._connect()) as db:
            values = dict(db.execute('SELECT slot,quantity FROM consumable_counts WHERE account=?', (account,)))
        return {slot: values.get(slot, 0) for slot in sorted(self.slots)}

    def purchase(self, *, account, operation, item_id, packs=1):
        if type(item_id) is not int or item_id not in self.products:
            raise ValueError('unknown consumable')
        if type(packs) is not int or not 1 <= packs <= 100:
            raise ValueError('invalid pack count')
        slot, units, price = self.products[item_id]
        return self._apply(account, operation, ['purchase', item_id, packs, units, price],
                           {slot: units * packs}, price * packs)

    def purchase_cart(self, *, account, operation, items):
        """Commit a complete reviewed cart in one transaction, including shared slots."""
        if not isinstance(items, (list, tuple)) or not 1 <= len(items) <= len(self.products):
            raise ValueError('invalid consumable cart')
        reviewed, changes, amount = [], {}, 0
        seen = set()
        for item in items:
            if not isinstance(item, (list, tuple)) or len(item) != 2:
                raise ValueError('invalid consumable line')
            identity, packs = item
            if type(identity) is not int or identity not in self.products or identity in seen:
                raise ValueError('unknown or duplicate consumable')
            if type(packs) is not int or not 1 <= packs <= 100:
                raise ValueError('invalid pack count')
            seen.add(identity)
            slot, units, price = self.products[identity]
            changes[slot] = changes.get(slot, 0) + units * packs
            amount += price * packs
            reviewed.append([identity, packs, units, price])
        return self._apply(account, operation, ['cart', sorted(reviewed)], changes, amount)

    def consume(self, *, account, operation, slots):
        # Derive slots from a verified completed game, never a client balance.
        if not isinstance(slots, (list, tuple)) or not slots or len(slots) > len(self.slots):
            raise ValueError('invalid consumption')
        if any(not isinstance(slot, str) or slot not in self.slots for slot in slots) or len(set(slots)) != len(slots):
            raise ValueError('invalid consumption slots')
        return self._apply(account, operation, ['consume', sorted(slots)],
                           {slot: -1 for slot in slots}, 0)

    def _apply(self, account, operation, payload, changes, amount):
        account, operation = self.ledger._identifier(account), self.ledger._identifier(operation)
        encoded = json.dumps(payload, separators=(',', ':'))
        with closing(self.ledger._connect()) as db:
            try:
                db.execute('BEGIN IMMEDIATE')
                prior = db.execute('SELECT payload,amount FROM consumable_transactions WHERE account=? AND operation=?',
                                   (account, operation)).fetchone()
                if prior is not None and prior != (encoded, amount):
                    raise ValueError('consumable operation already used')
                if prior is None:
                    if self.ledger._balance(db, account) < amount:
                        raise ValueError('insufficient VC')
                    for slot, delta in changes.items():
                        row = db.execute('SELECT quantity FROM consumable_counts WHERE account=? AND slot=?',
                                         (account, slot)).fetchone()
                        current = row[0] if row else 0
                        # A game consumes one of each active boost, not a negative stock.
                        quantity = max(0, current + delta)
                        if quantity > self.maximum:
                            raise ValueError('consumable quantity limit')
                        db.execute('''INSERT INTO consumable_counts VALUES (?,?,?)
                            ON CONFLICT(account,slot) DO UPDATE SET quantity=excluded.quantity''',
                                   (account, slot, quantity))
                    db.execute('INSERT INTO consumable_transactions VALUES (?,?,?,?)',
                               (account, operation, encoded, amount))
                quantities = dict(db.execute('SELECT slot,quantity FROM consumable_counts WHERE account=?', (account,)))
                balance = self.ledger._balance(db, account)
                db.commit()
            except BaseException:
                db.rollback()
                raise
        return {'balance_vc': balance, 'charged_vc': amount if prior is None else 0,
                'duplicate': prior is not None,
                'quantities': {slot: quantities.get(slot, 0) for slot in sorted(self.slots)}}
