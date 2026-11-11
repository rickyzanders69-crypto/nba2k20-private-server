from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import unittest

from server.mycareer.rewards import CareerRewardLedger
from server.stores.consumables import ConsumableInventory


class ConsumableTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'ledger.sqlite3'
        self.ledger = CareerRewardLedger(self.path, game_reward_vc=100000)
        self.ledger.grant_test_vc(account='player', operation='funds', amount=1000)
        self.products = {1: ('jump', 1, 100), 2: ('jump', 10, 500), 3: ('energy', 1, 200)}
        self.store = ConsumableInventory(self.ledger, self.products, maximum=20)

    def tearDown(self):
        self.temp.cleanup()

    def test_repeat_purchase_retry_and_reload(self):
        self.store.purchase(account='player', operation='first', item_id=1)
        result = self.store.purchase(account='player', operation='second', item_id=1)
        self.assertEqual(result['quantities']['jump'], 2)
        self.assertEqual(result['balance_vc'], 800)
        reloaded = ConsumableInventory(CareerRewardLedger(self.path, game_reward_vc=100000), self.products)
        retry = reloaded.purchase(account='player', operation='second', item_id=1)
        self.assertTrue(retry['duplicate'])
        self.assertEqual(retry['charged_vc'], 0)
        self.assertEqual(retry['quantities']['jump'], 2)
        self.assertEqual(reloaded.quantities(account='other')['jump'], 0)

    def test_consumption_is_once_per_game_and_never_negative(self):
        self.store.purchase(account='player', operation='pack', item_id=2)
        for _ in range(2):
            result = self.store.consume(account='player', operation='game1', slots=['jump', 'energy'])
        self.assertEqual(result['quantities'], {'energy': 0, 'jump': 9})
        self.assertEqual(result['balance_vc'], 500)
        self.store.consume(account='player', operation='game2', slots=['jump'])
        self.assertEqual(self.store.quantities(account='player')['jump'], 8)

    def test_failed_purchase_rolls_back_and_operation_cannot_change(self):
        self.store.purchase(account='player', operation='pack', item_id=2)
        for operation, item, packs in [('pack', 1, 1), ('large', 2, 2), ('poor', 3, 3)]:
            with self.assertRaises(ValueError):
                self.store.purchase(account='player', operation=operation, item_id=item, packs=packs)
        self.assertEqual(self.ledger.balance('player'), 500)
        self.assertEqual(self.store.quantities(account='player')['jump'], 10)
        self.store.purchase(account='player', operation='large', item_id=1)
        self.assertEqual(self.ledger.balance('player'), 400)

    def test_concurrent_retry_debits_once(self):
        def buy(_):
            return self.store.purchase(account='player', operation='same', item_id=2)
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(buy, range(2)))
        self.assertEqual(sum(r['duplicate'] for r in results), 1)
        self.assertEqual(self.ledger.balance('player'), 500)
        self.assertEqual(self.store.quantities(account='player')['jump'], 10)

    def test_reject_invalid_inputs_without_mutation(self):
        for identity, packs in [(True, 1), (999, 1), (1, True), (1, 0), (1, 101)]:
            with self.assertRaises(ValueError):
                self.store.purchase(account='player', operation='bad', item_id=identity, packs=packs)
        for slots in [[], ['jump', 'jump'], ['unknown']]:
            with self.assertRaises(ValueError):
                self.store.consume(account='player', operation='bad', slots=slots)
        self.assertEqual(self.ledger.balance('player'), 1000)
        self.assertEqual(self.store.quantities(account='player'), {'energy': 0, 'jump': 0})

    def test_cart_is_atomic_and_retry_survives_reload(self):
        result = self.store.purchase_cart(account='player', operation='cart', items=[(1, 2), (3, 1)])
        self.assertEqual(result['balance_vc'], 600)
        self.assertEqual(result['quantities'], {'jump': 2, 'energy': 1})
        reloaded = ConsumableInventory(self.ledger, self.products, maximum=20)
        retry = reloaded.purchase_cart(account='player', operation='cart', items=[(3, 1), (1, 2)])
        self.assertTrue(retry['duplicate'])
        self.assertEqual(retry['charged_vc'], 0)
        with self.assertRaises(ValueError):
            reloaded.purchase_cart(account='player', operation='too-many', items=[(1, 1), (2, 2)])
        self.assertEqual(reloaded.quantities(account='player'), {'jump': 2, 'energy': 1})
        self.assertEqual(self.ledger.balance('player'), 600)

    def test_cart_combines_single_and_pack_stock(self):
        result = self.store.purchase_cart(account='player', operation='mixed', items=[(1, 1), (2, 1)])
        self.assertEqual(result['quantities']['jump'], 11)
        self.assertEqual(result['balance_vc'], 400)
        with self.assertRaises(ValueError):
            self.store.purchase_cart(account='player', operation='duplicate', items=[(1, 1), (1, 1)])
