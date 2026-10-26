from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from server.mycareer.attribute_purchases import AttributePurchases
from server.mycareer.rewards import CareerRewardLedger


class AttributePurchaseTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.database = Path(self.directory.name)/'ledger.sqlite3'
        self.ledger = CareerRewardLedger(self.database, game_reward_vc=100000)
        self.ledger.grant_test_vc(account='player', operation='test', amount=100000)
        self.purchases = AttributePurchases(self.ledger)
        self.seed = dict(account='player', career='2', attributes={101:(10,20), 102:(30,40)})
        self.purchases.initialize_verified_career(**self.seed)
        self.order = dict(account='player', career='2', changes=[(101,10,11)])

    def test_purchase_survives_restart_and_concurrent_retry_charges_once(self):
        with ThreadPoolExecutor(max_workers=8) as executor:
            results=list(executor.map(lambda _:self.purchases.purchase(**self.order),range(16)))
        self.assertEqual(sum(r['charged_vc'] for r in results),100)
        restarted=AttributePurchases(CareerRewardLedger(self.database,game_reward_vc=100000))
        restarted.initialize_verified_career(**self.seed)
        self.assertEqual(restarted.levels(account='player',career='2'),{101:11,102:30})
        self.assertEqual(restarted.purchase(**self.order)['charged_vc'],0)
        self.assertEqual(self.ledger.balance('player'),99900)

    def test_multiple_attributes_are_one_charge_and_order_independent(self):
        order=self.order|{'changes':[(102,30,34),(101,10,12)]}
        result=self.purchases.purchase(**order)
        self.assertEqual(result['charged_vc'],600)
        self.assertEqual(self.purchases.purchase(**(order|{'changes':list(reversed(order['changes']))}))['charged_vc'],0)
        self.assertEqual(self.ledger.balance('player'),99400)

    def test_cap_stale_duplicate_unknown_and_insufficient_funds_reject_without_change(self):
        invalid=[[(101,10,21)],[(101,9,11)],[(101,10,10)],[(999,10,11)],
                 [(101,10,11),(101,10,12)],[(101,10,11),(102,30,41)]]
        for changes in invalid:
            with self.subTest(changes=changes),self.assertRaises(ValueError):
                self.purchases.purchase(**(self.order|{'changes':changes}))
        for changes in ({'account':'other'}, {'career':'other'}):
            with self.assertRaises(ValueError):self.purchases.purchase(**(self.order|changes))
        self.purchases.initialize_verified_career(account='poor',career='3',attributes={101:(10,20)})
        with self.assertRaises(ValueError):self.purchases.purchase(account='poor',career='3',changes=[(101,10,11)])
        self.assertEqual(self.ledger.balance('player'),100000)
        self.assertEqual(self.purchases.levels(account='player',career='2'),{101:10,102:30})

    def test_database_failure_after_receipt_insert_rolls_back_debit_and_every_level(self):
        with closing(self.ledger._connect()) as connection:
            connection.execute("""CREATE TRIGGER fail_attribute_update BEFORE UPDATE ON attribute_levels
                BEGIN SELECT RAISE(ABORT,'simulated storage failure'); END""")
            connection.commit()
        with self.assertRaises(sqlite3.Error):self.purchases.purchase(**self.order)
        self.assertEqual(self.ledger.balance('player'),100000)
        self.assertEqual(self.purchases.levels(account='player',career='2')[101],10)
        with closing(self.ledger._connect()) as connection:
            self.assertEqual(connection.execute('SELECT COUNT(*) FROM attribute_purchases').fetchone()[0],0)

    def test_old_receipt_cannot_roll_back_later_purchase_or_reset_seed(self):
        self.purchases.purchase(**self.order)
        self.purchases.purchase(**(self.order|{'changes':[(101,11,12)]}))
        with self.assertRaises(ValueError):self.purchases.purchase(**self.order)
        self.purchases.initialize_verified_career(**self.seed)
        with self.assertRaises(ValueError):self.purchases.initialize_verified_career(**(self.seed|{'attributes':{101:(10,30)}}))
        self.assertEqual(self.purchases.levels(account='player',career='2')[101],12)
        self.assertEqual(self.ledger.balance('player'),99800)
