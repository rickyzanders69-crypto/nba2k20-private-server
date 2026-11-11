import struct
import unittest
from server.stores.native_boost_checkout import parse_boost_cart, BOOST
from server.stores.consumable_prices import field
from tools.scripts.profile_sync_fixture import qword

def identifier(key,value):
    return struct.pack('>IIII',key,0x1423ADD2,value,0)

def cart(*,career=123,save=123,price=200,packs=1,kind=BOOST):
    return (qword(0x94C3C196,career)+qword(field('ITEM0_COUNT'),packs)
        +identifier(0xC1ED2239,kind)+qword(field('ITEM0_EXPECTED_PRICE'),price)
        +qword(0xD5E5F21D,save)+identifier(0xFD76CFBD,3653192864)+bytes(16))

class BoostCartTests(unittest.TestCase):
    def test_native_single_pack(self):
        value=parse_boost_cart(cart(),{3653192864:200})
        self.assertEqual(value.career_id,123)
        self.assertEqual(value.items,((3653192864,1),))

    def test_rejects_untrusted_cart_values(self):
        for options in ({'career':0,'save':0},{'save':124},{'price':0},{'packs':0},
                        {'packs':101},{'kind':0}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                parse_boost_cart(cart(**options),{3653192864:200})
        with self.assertRaises(ValueError):
            parse_boost_cart(cart(),{})

    def test_rejects_extra_fields_and_truncation(self):
        for request in (cart()[:-1],cart()+bytes(16),qword(99,1)+cart()):
            with self.assertRaises(ValueError):
                parse_boost_cart(request,{3653192864:200})

    def test_purchase_survives_restart_as_native_stock(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from server.mycareer.rewards import CareerRewardLedger
        from server.stores.native_boost_checkout import NativeBoostCheckout

        prices = {item: 200 for pair in NativeBoostCheckout.products_by_slot for item in pair}
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'ledger.db'
            ledger = CareerRewardLedger(path, game_reward_vc=100000)
            ledger.grant_test_vc(account='player', operation='seed', amount=1000)
            checkout = NativeBoostCheckout(ledger, prices=prices)
            with self.assertRaises(ValueError):
                checkout.purchase(cart(), account='player', career_id=124, operation='first')
            checkout.purchase_request(cart(), account='player', career_id=123, request_ids=['first'])
            ledger = CareerRewardLedger(path, game_reward_vc=100000)
            checkout = NativeBoostCheckout(ledger, prices=prices)
            retry = checkout.purchase_request(cart(), account='player', career_id=123, request_ids=['first'])
            self.assertTrue(retry['duplicate'])
            self.assertEqual(ledger.balance('player'), 800)
            records = checkout.stock_records(account='player')
            self.assertEqual(len(records), 320)
            self.assertEqual(records[:32], identifier(0xFEC00E03, 0x4822E8A5) + qword(0xE08B01F9, 10))
            self.assertEqual(checkout.stock_records(account='other')[16:32], qword(0xE08B01F9, 0))
            with self.assertRaises(ValueError):
                checkout.purchase_request(cart(packs=2), account='player', career_id=123, request_ids=['first'])
            second = checkout.purchase_request(cart(), account='player', career_id=123, request_ids=['second'])
            self.assertEqual(second['balance_vc'], 600)
            self.assertEqual(checkout.stock_records(account='player')[16:32], qword(0xE08B01F9, 20))


    def test_shared_checkout_accepts_all_packs_in_one_cart(self):
        import gzip
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from types import SimpleNamespace

        from server.mycareer.rewards import CareerRewardLedger
        from server.stores.native_boost_checkout import NativeBoostCheckout, is_boost_checkout

        prices = {item: 200 for pair in NativeBoostCheckout.products_by_slot for item in pair}
        request = qword(0x94C3C196, 123)
        for index, item in enumerate(prices):
            request += (
                qword(field(f'ITEM{index}_COUNT'), 1)
                + identifier(0xC1ED2239, BOOST)
                + qword(field(f'ITEM{index}_EXPECTED_PRICE'), 200)
                + qword(0xD5E5F21D, 123)
                + identifier(0xFD76CFBD, item)
            )
        request += bytes(16)
        self.assertTrue(is_boost_checkout(request))
        self.assertFalse(is_boost_checkout(cart(kind=0)))
        with TemporaryDirectory() as directory:
            ledger = CareerRewardLedger(Path(directory) / 'ledger.db', game_reward_vc=100000)
            ledger.grant_test_vc(account='player', operation='seed', amount=5000)
            checkout = NativeBoostCheckout(ledger, prices=prices)
            registration = SimpleNamespace(owner='player', _registered_build=self.assert_career)
            for _ in range(2):
                reply = checkout.response(request, registration=registration, request_ids=['mixed'])
                self.assertIn(qword(0x93B1E1E4, 2600), gzip.decompress(reply))
            self.assertEqual(ledger.balance('player'), 2600)
            self.assertEqual(sorted(checkout.inventory.quantities(account='player').values()), [11] * 6)

    def assert_career(self, career_id):
        self.assertEqual(career_id, 123)
