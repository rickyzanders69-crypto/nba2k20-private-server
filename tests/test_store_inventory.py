from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import tempfile
import unittest
from server.mycareer.rewards import CareerRewardLedger
from server.stores.inventory import StoreInventory


class StoreInventoryTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory();self.path=Path(self.folder.name)/'ledger.sqlite3'
        self.ledger=CareerRewardLedger(self.path,game_reward_vc=100000)
        self.ledger.grant_test_vc(account='player',operation='initial',amount=1000)
        self.items={1:(300,'top'),2:(700,'bottom'),3:(0,'shoes'),4:(200,'unmapped')}
        self.store=StoreInventory(self.ledger,self.items)
    def tearDown(self):self.folder.cleanup()

    def test_purchase_retry_ownership_equipment_and_database_reload(self):
        first=self.store.purchase(account='player',item_ids=[1,3])
        self.assertEqual(first['charged_vc'],300);self.assertEqual(first['balance_vc'],700)
        self.store.equip(account='player',career='rookie',slot='top',item_id=1)
        self.store.equip(account='player',career='rookie',slot='shoes',item_id=3)
        reloaded=StoreInventory(CareerRewardLedger(self.path,game_reward_vc=100000),self.items)
        repeat=reloaded.purchase(account='player',item_ids=[3,1])
        self.assertTrue(repeat['duplicate']);self.assertEqual(repeat['balance_vc'],700)
        self.assertEqual(repeat['charged_vc'],0)
        self.assertEqual(reloaded.owned(account='player'),[1,3])
        self.assertEqual(reloaded.equipped(account='player',career='rookie'),{'top':1,'shoes':3})
        self.assertEqual(reloaded.equipped(account='player',career='other'),{})
        self.assertEqual(reloaded.owned(account='other'),[])
        reloaded.unequip(account='player',career='rookie',slot='shoes')
        self.assertEqual(reloaded.equipped(account='player',career='rookie'),{'top':1})
        self.assertEqual(reloaded.owned(account='player'),[1,3])
        result=reloaded.purchase(account='player',item_ids=[1,2])
        self.assertEqual(result['charged_vc'],700);self.assertEqual(result['balance_vc'],0)

    def test_insufficient_funds_roll_back_receipt_and_ownership(self):
        self.store.purchase(account='player',item_ids=[2])
        with self.assertRaises(ValueError):self.store.purchase(account='player',item_ids=[1,4])
        self.assertEqual(self.store.owned(account='player'),[2])
        self.assertEqual(self.ledger.balance('player'),300)
        with closing(self.ledger._connect()) as connection:
            self.assertEqual(connection.execute('SELECT COUNT(*) FROM store_purchases').fetchone()[0],1)

    def test_wrong_slot_unowned_item_and_unmapped_binding_rejected(self):
        with self.assertRaises(ValueError):self.store.equip(account='player',career='rookie',slot='top',item_id=1)
        self.store.purchase(account='player',item_ids=[1,4])
        for slot,identity in [('shoes',1),('top',4),('unmapped',4)]:
            with self.assertRaises(ValueError):self.store.equip(account='player',career='rookie',slot=slot,item_id=identity)
        self.assertEqual(self.store.equipped(account='player',career='rookie'),{})

    def test_concurrent_duplicate_purchase_debits_once(self):
        def purchase(_):
            store=StoreInventory(CareerRewardLedger(self.path,game_reward_vc=100000),self.items)
            return store.purchase(account='player',item_ids=[1])
        with ThreadPoolExecutor(max_workers=2) as workers:results=list(workers.map(purchase,range(2)))
        self.assertEqual(sum(result['duplicate'] for result in results),1)
        self.assertEqual(self.ledger.balance('player'),700)
        self.assertEqual(self.store.owned(account='player'),[1])

    def test_untrusted_cart_rejected_without_spending(self):
        for cart in ([1,1],[True],[999],[],[1]*25):
            with self.assertRaises(ValueError):self.store.purchase(account='player',item_ids=cart)
        self.assertEqual(self.ledger.balance('player'),1000)
        self.assertEqual(self.store.owned(account='player'),[])
