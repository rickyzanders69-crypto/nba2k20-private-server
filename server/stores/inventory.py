"""Atomic local cosmetic ownership/equipment storage; native adapters are separate."""
from contextlib import closing
import hashlib
import json
from types import MappingProxyType


# Native cart storage: 100 entries, stride 0x2D8; completion receipt: 100 x 0x20.
MAX_CART_ITEMS = 100


class StoreInventory:
    def __init__(self, ledger, items):
        # Bind prices and slots to reviewed server definitions, never cart values.
        if not isinstance(items, dict) or not 1 <= len(items) <= 2048:
            raise ValueError('invalid inventory catalog')
        reviewed = {}
        for identity, definition in items.items():
            if type(identity) is not int or not 0 < identity <= 0xFFFFFFFF:
                raise ValueError('invalid inventory item')
            if not isinstance(definition, tuple) or len(definition) != 2:
                raise ValueError('invalid inventory definition')
            price, slot = definition
            if type(price) is not int or not 0 <= price <= 1000000 or slot not in {'top','bottom','shoes','unmapped'}:
                raise ValueError('invalid inventory definition')
            reviewed[identity] = definition
        self.items = MappingProxyType(reviewed)
        self.ledger = ledger
        with closing(ledger._connect()) as connection:
            connection.execute('''CREATE TABLE IF NOT EXISTS store_owned (
                account TEXT NOT NULL, item_id INTEGER NOT NULL,
                PRIMARY KEY(account,item_id))''')
            connection.execute('''CREATE TABLE IF NOT EXISTS store_equipped (
                account TEXT NOT NULL, career TEXT NOT NULL, slot TEXT NOT NULL,
                item_id INTEGER NOT NULL, PRIMARY KEY(account,career,slot))''')
            connection.commit()

    def purchase(self, *, account, item_ids):
        account = self.ledger._identifier(account)
        if not isinstance(item_ids, (list,tuple)) or not 1 <= len(item_ids) <= MAX_CART_ITEMS:
            raise ValueError('invalid store cart')
        if any(type(identity) is not int or identity not in self.items for identity in item_ids) or len(set(item_ids)) != len(item_ids):
            raise ValueError('invalid store cart item')
        identities = sorted(item_ids)
        encoded = json.dumps([(identity,self.items[identity][0]) for identity in identities],separators=(',',':'))
        digest = hashlib.sha256(encoded.encode()).hexdigest()
        with closing(self.ledger._connect()) as connection:
            try:
                connection.execute('BEGIN IMMEDIATE')
                prior = connection.execute('SELECT amount,items FROM store_purchases WHERE account=? AND digest=?',
                                           (account,digest)).fetchone()
                duplicate = prior is not None
                if prior:
                    amount, previous = prior
                    if previous != encoded:raise ValueError('store receipt mismatch')
                else:
                    owned = {row[0] for row in connection.execute('SELECT item_id FROM store_owned WHERE account=?',(account,))}
                    amount = sum(self.items[identity][0] for identity in identities if identity not in owned)
                    if self.ledger._balance(connection,account) < amount:
                        raise ValueError('insufficient VC')
                    connection.execute('INSERT INTO store_purchases VALUES (?,?,?,?)',(account,digest,amount,encoded))
                    connection.executemany('INSERT OR IGNORE INTO store_owned VALUES (?,?)',
                                           ((account,identity) for identity in identities))
                balance = self.ledger._balance(connection,account)
                connection.commit()
            except BaseException:
                connection.rollback();raise
        return {'balance_vc':balance,'charged_vc':0 if duplicate else amount,'duplicate':duplicate,'owned':identities}

    def owned(self, *, account):
        account = self.ledger._identifier(account)
        with closing(self.ledger._connect()) as connection:
            return [row[0] for row in connection.execute('SELECT item_id FROM store_owned WHERE account=? ORDER BY item_id',(account,))]

    def equip(self, *, account, career, slot, item_id):
        account,career = self.ledger._identifier(account),self.ledger._identifier(career)
        if slot not in {'top','bottom','shoes'} or type(item_id) is not int or item_id not in self.items or self.items[item_id][1] != slot:
            raise ValueError('invalid equipment binding')
        with closing(self.ledger._connect()) as connection:
            try:
                connection.execute('BEGIN IMMEDIATE')
                if not connection.execute('SELECT 1 FROM store_owned WHERE account=? AND item_id=?',(account,item_id)).fetchone():
                    raise ValueError('item is not owned')
                connection.execute('''INSERT INTO store_equipped VALUES (?,?,?,?)
                    ON CONFLICT(account,career,slot) DO UPDATE SET item_id=excluded.item_id''',(account,career,slot,item_id))
                connection.commit()
            except BaseException:
                connection.rollback();raise

    def equipped(self, *, account, career):
        account,career = self.ledger._identifier(account),self.ledger._identifier(career)
        with closing(self.ledger._connect()) as connection:
            return dict(connection.execute('SELECT slot,item_id FROM store_equipped WHERE account=? AND career=?',(account,career)))

    def unequip(self, *, account, career, slot):
        account,career = self.ledger._identifier(account),self.ledger._identifier(career)
        if slot not in {'top','bottom','shoes'}:
            raise ValueError('invalid equipment slot')
        with closing(self.ledger._connect()) as connection:
            connection.execute('DELETE FROM store_equipped WHERE account=? AND career=? AND slot=?',
                               (account,career,slot))
            connection.commit()
