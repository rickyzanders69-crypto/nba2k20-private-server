import gzip
import json
from pathlib import Path
import struct
import tempfile
import threading
import http.client
import unittest
import zlib
from server.mycareer.rewards import CareerRewardLedger
from server.stores.native_checkout import NativeClothingCheckout
from server.research_server import ResearchServer
from tools.scripts.profile_sync_fixture import qword
from tools.scripts.response_fixture import inspect_response_fixture
from tests.test_store_catalog import item


def cart(items=None,user=42):
    if items is None:items=[{'item_crc':123,'item_type':0x298EC8AA,'savebound':False,'count':1,'expected_price':200}]
    blob=zlib.compress(json.dumps(items).encode()+b'\0')
    return qword(0xD5E5F21D,user)+struct.pack('>IIII',0x3D366503,0x36182E83,0,len(blob))+bytes(16)+blob


def inventory_request(user=42,page='TYPE:STORE'):
    query=page.encode('utf-16be')+b'\xa5\xa5'
    return qword(0xD5E5F21D,user)+struct.pack('>IIII',0x952EF509,0x7A4D534C,0,len(query))+bytes(16)+query


def owned_items(response):
    raw=gzip.decompress(response)
    field=next(r for r in inspect_response_fixture(response)['records'] if r['field_id']=='603bd442')
    at=field['payload_offset'];return json.loads(zlib.decompress(raw[at:at+field['payload_bytes']])[:-1])


class NativeClothingCheckoutTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory();self.root=Path(self.folder.name)
        self.catalog=self.root/'catalog.json';self.catalog.write_text(json.dumps([dict(item(),price=200)]))
        self.ledger=CareerRewardLedger(self.root/'ledger.sqlite3',game_reward_vc=100000)
        self.ledger.grant_test_vc(account='local-research-player',operation='seed',amount=1000)
        self.adapter=NativeClothingCheckout(self.ledger,self.catalog,42)
    def tearDown(self):self.folder.cleanup()

    def test_registry_authorizes_each_career_for_checkout_and_inventory(self):
        owned={42,43}
        def verify(identity):
            if identity not in owned:raise ValueError('unknown owned career identity')
        adapter=NativeClothingCheckout(self.ledger,self.catalog,verify_career=verify)
        adapter.purchase(cart(user=43))
        self.assertEqual(len(owned_items(adapter.owned_response(inventory_request(user=42)))),1)
        # New registered builds work without rebuilding the adapter.
        owned.add(44)
        adapter.purchase(cart(user=44))
        for identity in (0,45):
            with self.assertRaises(ValueError):adapter.purchase(cart(user=identity))
            with self.assertRaises(ValueError):adapter.owned_response(inventory_request(user=identity))
        self.assertEqual(self.ledger.balance(adapter.account),800)
        reloaded=NativeClothingCheckout(self.ledger,self.catalog,verify_career=verify)
        self.assertEqual(len(owned_items(reloaded.owned_response(inventory_request(user=44)))),1)

    def test_native_receipt_owned_records_retry_and_reload(self):
        self.assertEqual(owned_items(self.adapter.owned_response(inventory_request())),[])
        response=self.adapter.purchase(cart());raw=gzip.decompress(response)
        records=inspect_response_fixture(response)['records'];fields={r['field_id']:r for r in records}
        self.assertEqual(struct.unpack_from('>I',raw,8)[0],0x504521A8)
        self.assertEqual(struct.unpack_from('>I',raw,fields['fd76cfbd']['offset']+8)[0],123)
        self.assertEqual(struct.unpack_from('>Q',raw,fields['8f1fa615']['offset']+8)[0],123)
        again=NativeClothingCheckout(self.ledger,self.catalog,42)
        self.assertEqual(again.purchase(gzip.compress(cart())),response)
        self.assertEqual(self.ledger.balance('local-research-player'),800)
        self.assertEqual(owned_items(again.owned_response(inventory_request())),[{'item_id':123,'instance_id':123}])
        with self.assertRaises(ValueError):again.owned_response(inventory_request(user=43))

    def test_full_catalog_cart_receipts_retry_and_native_limit(self):
        catalog=[dict(item(),item_id=i,_item_id=i,cname=f'synthetic_{i}',price=0) for i in range(1,102)]
        self.catalog.write_text(json.dumps(catalog))
        adapter=NativeClothingCheckout(self.ledger,self.catalog,42)
        entries=[{'item_crc':i,'item_type':0x298EC8AA,'savebound':False,'count':1,'expected_price':0}
                 for i in range(1,102)]
        with self.assertRaises(ValueError):adapter.purchase(cart(entries))
        self.assertEqual(adapter.inventory.owned(account=adapter.account),[])
        response=adapter.purchase(cart(entries[:95]))
        records=inspect_response_fixture(response)['records']
        self.assertEqual(sum(r['field_id']=='8f1fa615' for r in records),95)
        self.assertEqual(len(owned_items(adapter.owned_response(inventory_request()))),95)
        self.assertEqual(adapter.purchase(cart(entries[:95])),response)
        adapter.purchase(cart(entries[:100]))
        reloaded=NativeClothingCheckout(self.ledger,self.catalog,42)
        self.assertEqual(len(owned_items(reloaded.owned_response(inventory_request()))),100)
        self.assertEqual(self.ledger.balance(adapter.account),1000)

    def test_native_closet_pages_retrieve_only_owned_items(self):
        self.adapter.purchase(cart())
        flag=struct.pack('>IIII',0x35E1174C,0x6314DB26,1,0)
        for page in ('PAGE:CLOSET_NBA_CLOTHING','PAGE:CLOSET_PARK_CLOTHING','PAGE:CLOSET_PROAM_CLOTHING',
                     'LOOK_CATEGORY:CUTSCENE'):
            self.assertEqual(owned_items(self.adapter.owned_response(flag+inventory_request(page=page))),
                             [{'item_id':123,'instance_id':123}])
        with self.assertRaises(ValueError):
            self.adapter.owned_response(inventory_request(page='PAGE:UNSUPPORTED'))

    def test_invalid_carts_never_grant_or_debit(self):
        original={'item_crc':123,'item_type':0x298EC8AA,'savebound':False,'count':1,'expected_price':200}
        cases=[cart(user=43),cart([]),cart([original,original]),cart([dict(original,item_crc=999)]),
               cart([dict(original,expected_price=0)]),cart([dict(original,count=2)]),
               cart([dict(original,item_type=0xBEB8F114)]),cart([dict(original,savebound=True)]),
               cart([dict(original,coupon_ids=[1])]),gzip.compress(bytes(65537)),b'invalid']
        for body in cases:
            with self.assertRaises(ValueError):self.adapter.purchase(body)
        self.assertEqual(self.ledger.balance('local-research-player'),1000)
        self.assertEqual(self.adapter.inventory.owned(account='local-research-player'),[])

    def test_wardrobe_check_flag_preserves_ownership_and_binding(self):
        self.adapter.purchase(cart())
        flag=struct.pack('>IIII',0x35E1174C,0x6314DB26,1,0)
        self.assertEqual(owned_items(self.adapter.owned_response(flag+inventory_request())),
                         [{'item_id':123,'instance_id':123}])
        for body in (flag+inventory_request(user=43),flag+flag+inventory_request(),
                     struct.pack('>IIII',0x35E1174C,0x6314DB26,2,0)+inventory_request()):
            with self.assertRaises(ValueError):self.adapter.owned_response(body)
        self.assertEqual(self.ledger.balance('local-research-player'),800)

    def test_insufficient_funds_no_native_success_or_ownership(self):
        other=NativeClothingCheckout(CareerRewardLedger(self.root/'empty.sqlite3',game_reward_vc=100000),self.catalog,42)
        with self.assertRaises(ValueError):other.purchase(cart())
        self.assertEqual(owned_items(other.owned_response(inventory_request())),[])

    def test_http_clothing_route_is_separate_from_attribute_checkout(self):
        server=ResearchServer(0,profile_store=self.root/'profile',reward_ledger=self.root/'ledger.sqlite3',
                              store_probe=True,store_catalog_path=self.catalog,clothing_checkout=True,store_career_id=42)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        def post(route,body):
            connection=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
            try:
                connection.request('POST',route,body);response=connection.getresponse()
                self.assertEqual(response.status,200);return response.read()
            finally:connection.close()
        try:
            self.assertIsNone(server.attribute_checkout)
            result=post('/research/clothing-checkout',cart())
            self.assertEqual(struct.unpack_from('>I',gzip.decompress(result),8)[0],0x504521A8)
            self.assertEqual(owned_items(post('/research/store-inventory-probe',inventory_request())),[{'item_id':123,'instance_id':123}])
            self.assertEqual(server.clothing_purchase_successes,1)
            self.assertEqual(server.upload_commits,0)
            rejected=post('/research/clothing-checkout',cart(user=43))
            self.assertEqual(struct.unpack_from('>I',gzip.decompress(rejected),8)[0],0x0BADC0DE)
        finally:server.shutdown();server.server_close();thread.join(5)
