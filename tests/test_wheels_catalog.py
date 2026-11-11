import json
from pathlib import Path
import tempfile
import unittest
import zlib

from server.stores.catalog import NativeStoreCatalog, WHEELS_PAGE, validate_wheels_catalog_binding
from tests.test_store_catalog import item, request
from tools.scripts.wheels_store_catalog import extend_skateboard_catalog, extend_wheels_catalog


class WheelsCatalogTests(unittest.TestCase):
    def test_vehicle_purchase_is_opt_in_durable_and_validated(self):
        from server.stores.native_checkout import NativeClothingCheckout
        from server.mycareer.rewards import CareerRewardLedger
        from tests.test_native_clothing_checkout import cart, inventory_request, owned_items
        rows = extend_skateboard_catalog([], [self.product()])
        rows[0]['price'] = 100
        identity = self.product()['item_id']
        entry = dict(item_crc=identity,item_type=0x298EC8AA,savebound=False,count=1,expected_price=100)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'catalog.json'; path.write_text(json.dumps(rows))
            ledger = CareerRewardLedger(Path(folder)/'ledger.sqlite3',game_reward_vc=100000)
            ledger.grant_test_vc(account='local-research-player',operation='seed',amount=1000)
            with self.assertRaises(ValueError):
                NativeClothingCheckout(ledger,path,42).purchase(cart([entry]))
            adapter = NativeClothingCheckout(ledger,path,42,wheels_checkout=True)
            for change in ({'savebound':True},{'item_type':1},{'count':2},{'expected_price':0},{'item_crc':1}):
                with self.assertRaises(ValueError):adapter.purchase(cart([dict(entry,**change)]))
            with self.assertRaises(ValueError):adapter.purchase(cart([entry],user=43))
            first = adapter.purchase(cart([entry]))
            self.assertEqual(first,adapter.purchase(cart([entry])))
            reopened = NativeClothingCheckout(ledger,path,42,wheels_checkout=True)
            self.assertEqual(owned_items(reopened.owned_response(inventory_request())),
                             [{'item_id':identity,'instance_id':identity}])
            self.assertEqual(owned_items(reopened.owned_response(inventory_request(page='PAGE:MYPLAYER_EQUIPMENT'))),
                             [{'item_id':identity,'instance_id':identity}])
            self.assertEqual(owned_items(reopened.owned_response(inventory_request(page='PAGE:CLOSET_PARK_CLOTHING'))),[])

    def product(self):
        name = 'SKATEBOARD_FRAME_TEST'
        identity = zlib.crc32(name.encode())
        return dict(item_id=identity, embedded_item_id=identity, flags=0x30017,
                    thumbnail='store/thumbnails/' + name + '.iff')

    def test_page_is_opt_in_and_native_request_replays(self):
        rows = extend_skateboard_catalog([item()], [self.product()])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'catalog.json'
            path.write_text(json.dumps(rows))
            with self.assertRaises(ValueError):
                NativeStoreCatalog(path).response(request(page=WHEELS_PAGE))
            catalog = NativeStoreCatalog(path, wheels_store=True)
            self.assertTrue(catalog.response(request(page=WHEELS_PAGE)))
            self.assertEqual(catalog.wheels_ids, {self.product()['item_id']})

    def test_mismatched_identity_and_wrong_parts_rejected(self):
        for field, value in [('embedded_item_id', 1), ('flags', 0x4004),
                             ('thumbnail', 'store/thumbnails/SHIRT.iff')]:
            with self.assertRaises(ValueError):
                extend_skateboard_catalog([item()], [dict(self.product(), **{field: value})])

    def test_native_vehicle_parent_and_part_tags(self):
        for name, flag, page, category in (
                ('CRUISER_FRAME_TEST', 0x17, 'BEACH_CRUISER', 'BC_FRAMES'),
                ('BMX_BAR_TEST', 0x1a, 'BMX_BIKE', 'BMX_HANDLE_BARS'),
                ('LOWRIDER_FENDER_TEST', 0x1c, 'LOW_RIDER', 'LR_FENDERS'),
                ('SCOOTERRAZOR_GRIP_TEST', 0x1a, 'SCOOTER', 'SCOOTER_HANDLE_BAR'),
                ('HOVERBOARD_01', 0x17, 'HOVERBOARD', 'HOVER_BOARD')):
            identity = zlib.crc32(name.encode())
            product = dict(item_id=identity, embedded_item_id=identity, flags=0x30000 | flag,
                           thumbnail='store/thumbnails/' + name + '.iff')
            row = extend_wheels_catalog([], [product])[0]
            self.assertIn(zlib.crc32(('PAGE:' + page).encode()), row['tag_crcs'])
            self.assertIn(zlib.crc32(('STORE_CATEGORY:' + category).encode()), row['tag_crcs'])
            if category.startswith(('BC_', 'BMX_', 'LR_')) and not category.endswith('_FRAMES'):
                self.assertIn(zlib.crc32(('STORE_CATEGORY:' + category.split('_')[0] + '_PARTS').encode()), row['tag_crcs'])
            with self.assertRaises(ValueError):
                extend_wheels_catalog([], [dict(product, flags=0x4004)])

    def test_empty_vehicle_category_rejected_before_live_use(self):
        from tests.test_wheels_layout import category
        rows = extend_skateboard_catalog([], [self.product()])
        cell = category()
        with tempfile.TemporaryDirectory() as folder:
            catalog, layout = Path(folder)/'catalog.json', Path(folder)/'layout.json'
            catalog.write_text(json.dumps(rows))
            layout.write_text(json.dumps({'WHEELZ': [[[cell]]]}))
            validate_wheels_catalog_binding(catalog, layout)
            cell['tag'] = 'STORE_CATEGORY:SCOOTER_BODY'
            layout.write_text(json.dumps({'WHEELZ': [[[cell]]]}))
            with self.assertRaises(ValueError):validate_wheels_catalog_binding(catalog, layout)
