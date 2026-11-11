import copy
import json
from pathlib import Path
import tempfile
import unittest
import zlib
from tools.scripts.tattoo_store_catalog import extend_tattoo_catalog
from server.stores.catalog import NativeStoreCatalog,NativeStoreLayout,validate_tattoo_layout_binding,TATTOOS_PAGE
from server.stores.native_checkout import NativeClothingCheckout
from server.mycareer.rewards import CareerRewardLedger
from tests.test_native_clothing_checkout import cart,inventory_request,owned_items
from tests.test_store_catalog import item,request

class TattooCatalogTests(unittest.TestCase):
    def test_explicit_tattoo_checkout_retry_reload_and_filter_isolation(self):
        rows=extend_tattoo_catalog([item()],[self.product()])
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'catalog.json';path.write_text(json.dumps(rows))
            catalog=NativeStoreCatalog(path,tattoo_store=True)
            ledger=CareerRewardLedger(Path(folder)/'vc.sqlite3',game_reward_vc=100000)
            ledger.grant_test_vc(account='local-research-player',operation='fund',amount=3000)
            adapter=NativeClothingCheckout(ledger,catalog,42,tattoo_checkout=True)
            entry=dict(item_crc=self.product()['item_id'],item_type=0x298EC8AA,savebound=False,count=1,expected_price=2000)
            for key,value in (('expected_price',1),('count',100),('savebound',True),('item_type',0)):
                with self.assertRaises(ValueError):adapter.purchase(cart([dict(entry,**{key:value})]))
            self.assertEqual(ledger.balance(adapter.account),3000)
            adapter.purchase(cart([entry]));adapter.purchase(cart([entry]))
            self.assertEqual(ledger.balance(adapter.account),1000)
            import gzip,struct
            paired=gzip.decompress(adapter.purchase(cart([dict(entry,count=2)])))
            from tools.scripts.response_fixture import inspect_response_fixture
            instances=[struct.unpack_from('>Q',paired,f['offset']+8)[0]
                       for f in inspect_response_fixture(paired)['records'] if f['field_id']=='8f1fa615']
            self.assertEqual(len(instances),2)
            self.assertEqual(len(set(instances)),2)
            self.assertEqual(ledger.balance(adapter.account),1000)
            reloaded=NativeClothingCheckout(ledger,catalog,42,tattoo_checkout=True)
            self.assertEqual(len(owned_items(reloaded.owned_response(inventory_request()))),1)
            self.assertEqual(owned_items(reloaded.owned_response(inventory_request(page='CATEGORY:FIREWORK'))),[])
            with self.assertRaises(ValueError):reloaded.purchase(cart([entry],user=43))
            clothing=NativeClothingCheckout(ledger,catalog,42)
            self.assertEqual(owned_items(clothing.owned_response(inventory_request())),[])

    def product(self):
        identity=zlib.crc32(b'SYNTHETIC_DESIGN')
        return dict(item_id=identity,embedded_item_id=identity,flags=0x10000,price=2000,thumbnail='store/thumbnails/SYNTHETIC_DESIGN.iff')

    def test_opt_in_and_checkout_separation(self):
        source=[item()];before=copy.deepcopy(source)
        rows=extend_tattoo_catalog(source,[self.product()]);self.assertEqual(source,before)
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'catalog.json';p.write_text(json.dumps(rows))
            disabled=NativeStoreCatalog(p)
            with self.assertRaises(ValueError):disabled.response(request(page=TATTOOS_PAGE))
            enabled=NativeStoreCatalog(p,tattoo_store=True)
            self.assertTrue(enabled.response(request(page=TATTOOS_PAGE)))
            ledger=CareerRewardLedger(Path(folder)/'vc.sqlite3',game_reward_vc=100000)
            adapter=NativeClothingCheckout(ledger,enabled,42)
            self.assertNotIn(self.product()['item_id'],adapter.prices)
            with self.assertRaises(ValueError):adapter.purchase(cart([dict(item_crc=self.product()['item_id'],item_type=0x298EC8AA,savebound=False,count=1,expected_price=5000)]))
            self.assertEqual(ledger.balance(adapter.account),0)

    def test_reject_unverified_records(self):
        for key,value in (('flags',0x4004),('embedded_item_id',1),('thumbnail','store/thumbnails/OTHER.iff')):
            product=self.product();product[key]=value
            with self.assertRaises(ValueError):extend_tattoo_catalog([], [product])

    def test_missing_layout_crash_configuration_rejected(self):
        rows=extend_tattoo_catalog([item()],[self.product()])
        cell=dict(cell_size='TWO_BY_ONE',store_type='SWAG_2KCOLLECTION',description='',title='Clothes',flag='NONE',tag='STORE_CATEGORY:CLOTHES',logo_guid='store/image/test.png')
        directory=dict(version=1,SWAGS=[[[cell]]])
        with tempfile.TemporaryDirectory() as folder:
            cp=Path(folder)/'catalog.json';lp=Path(folder)/'layout.json'
            cp.write_text(json.dumps(rows));lp.write_text(json.dumps(directory))
            with self.assertRaises(ValueError):validate_tattoo_layout_binding(cp,lp)
            tattoo=dict(cell,store_type='TATTOOS',title='Tattoo Designs',tag='STORE_CATEGORY:SERVER_TATTOO_DESIGNS')
            directory['TATTOOS']=[[[tattoo]]];lp.write_text(json.dumps(directory))
            NativeStoreLayout(lp);validate_tattoo_layout_binding(cp,lp)
            tattoo['tag']='STORE_CATEGORY:EMPTY';lp.write_text(json.dumps(directory))
            with self.assertRaises(ValueError):validate_tattoo_layout_binding(cp,lp)
