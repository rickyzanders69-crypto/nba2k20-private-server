import gzip
import http.client
import json
from pathlib import Path
import struct
import tempfile
import threading
import unittest

from server.mycareer.native_attribute_checkout import NativeAttributeCheckout,parse_checkout,field_crc,ACCOUNT
from server.mycareer.registration import LocalCareerRegistration
from server.mycareer.rewards import CareerRewardLedger
from server.research_server import ResearchServer
from tests.test_career_registration import request_build,response_id
from tools.scripts.profile_sync_fixture import qword
from server.mycareer.pricing import COMMON


def checkout(career_id,changes):
    records=[qword(0x94C3C196,career_id)]
    for index,(name,previous,target) in enumerate(changes):
        records.extend((struct.pack('>IIII',0xFD76CFBD,0x1423ADD2,name,0),
                        struct.pack('>IIII',0xC1ED2239,0x1423ADD2,0xBEB8F114,0),
                        qword(0xD5E5F21D,career_id)))
        for suffix,value in (('FROM_LEVEL',previous),('TO_LEVEL',target),
                             ('PRICE',(target-previous)*100),('CLOUD_SAVE_ID',career_id)):
            records.append(qword(field_crc(f'ITEM{index}_{suffix}'),value))
    return b''.join(records)+bytes(16)


class NativeCheckoutTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.registry=LocalCareerRegistration(self.root/'registry.sqlite3','build')
        self.career_id=response_id(self.registry.register(request_build()))
        digest,caps=self.registry.attribute_caps(self.career_id)
        self.limits=self.root/'limits.json'
        self.limits.write_text(json.dumps({'career_id':self.career_id,'registration_digest':digest,
            'attributes':{str(name):{'level':0,'cap':cap,'upgradeable':name>=6} for name,cap in caps.items()}}))
        self.ledger=CareerRewardLedger(self.root/'vc.sqlite3',game_reward_vc=100000)
        self.ledger.grant_test_vc(account=ACCOUNT,operation='test',amount=100000)

    def test_native_response_has_committed_balance_and_matching_attribute_transitions(self):
        adapter=NativeAttributeCheckout(self.ledger,self.registry,self.limits)
        request=checkout(self.career_id,[(6,0,1),(7,0,2)])
        self.assertEqual(parse_checkout(gzip.compress(request)),(self.career_id,[(6,0,1),(7,0,2)]))
        body=gzip.decompress(adapter.purchase(request))
        groups={}
        for offset in range(0,len(body)-16,16):
            field,marker=struct.unpack_from('>II',body,offset)
            groups.setdefault(field,[]).append(struct.unpack_from('>I' if marker==0x1423ADD2 else '>Q',body,offset+8)[0])
        self.assertEqual(groups[0xE3920695],[0x504521A8])
        self.assertEqual(groups[0x93B1E1E4],[99700])
        self.assertEqual(groups[0x2F228FB7],[6,7])
        self.assertEqual(groups[0x1D85F783],[0,0])
        self.assertEqual(groups[0x8F3E5552],[1,2])
        restarted=NativeAttributeCheckout(self.ledger,self.registry,self.limits)
        restarted.purchase(request)
        self.assertEqual(self.ledger.balance(ACCOUNT),99700)
        names=list(range(6,25))
        quote=(b''.join(struct.pack('>IIII',0x68B693B2,0x1423ADD2,name,0) for name in names)
               +b''.join(qword(0x6DBE0EA3,{6:1,7:2}.get(name,0)) for name in names)
               +b''.join(qword(field,self.career_id if field==0xD5E5F21D else 0) for field in sorted(COMMON))+bytes(16))
        self.assertTrue(restarted.quote_levels_match(quote))
        self.assertFalse(restarted.quote_levels_match(quote.replace(qword(0x6DBE0EA3,2),qword(0x6DBE0EA3,0))))

    def test_bad_price_schema_career_caps_and_nonupgradeable_attributes_rejected(self):
        adapter=NativeAttributeCheckout(self.ledger,self.registry,self.limits)
        good=checkout(self.career_id,[(6,0,1)])
        bad_price=good.replace(qword(field_crc('ITEM0_PRICE'),100),qword(field_crc('ITEM0_PRICE'),0))
        for request in (bad_price,good[:-1],b'x'*65537,checkout(999,[(6,0,1)]),
                        checkout(self.career_id,[(6,0,7)]),checkout(self.career_id,[(1,0,1)]),
                        checkout(self.career_id,[(6,0,1),(6,0,2)])):
            with self.assertRaises(ValueError):adapter.purchase(request)
        self.assertEqual(self.ledger.balance(ACCOUNT),100000)
        data=json.loads(self.limits.read_text());data['attributes']['6']['cap']=75
        self.limits.write_text(json.dumps(data))
        with self.assertRaises(ValueError):NativeAttributeCheckout(self.ledger,self.registry,self.limits)

    def test_switching_careers_preserves_separate_caps_levels_and_retry_receipts(self):
        second = LocalCareerRegistration(self.root/'registry.sqlite3', 'second-build')
        request = request_build(1).replace(qword(0xBDFE4551, 6), qword(0xBDFE4551, 2))
        second_id = response_id(second.register(request))
        digest, caps = second.attribute_caps(second_id)
        second_limits = self.root/'second.json'
        second_limits.write_text(json.dumps({'career_id': second_id, 'registration_digest': digest,
            'attributes': {str(name): {'level': 0, 'cap': cap, 'upgradeable': name >= 6}
                           for name, cap in caps.items()}}))
        paths = [self.limits, second_limits]
        adapter = NativeAttributeCheckout(self.ledger, self.registry, self.limits)
        adapter.add_verified_career(json.loads(second_limits.read_text()), self.registry)
        first_order = checkout(self.career_id, [(6, 0, 3)])
        second_order = checkout(second_id, [(6, 0, 2)])
        adapter.purchase(first_order)
        with self.assertRaises(ValueError):
            adapter.purchase(checkout(second_id, [(6, 0, 3)]))
        adapter.purchase(second_order)
        adapter.add_verified_career(json.loads(second_limits.read_text()), self.registry)
        self.assertEqual(adapter.store.levels(account=ACCOUNT,career=str(second_id))[6],2)
        self.assertEqual(self.ledger.balance(ACCOUNT), 99500)
        reopened = NativeAttributeCheckout(self.ledger, second, paths)
        reopened.purchase(second_order)
        reopened.purchase(first_order)
        self.assertEqual(self.ledger.balance(ACCOUNT), 99500)
        self.assertEqual(reopened.store.levels(account=ACCOUNT, career=str(self.career_id))[6], 3)
        self.assertEqual(reopened.store.levels(account=ACCOUNT, career=str(second_id))[6], 2)
        with self.assertRaisesRegex(ValueError, 'duplicate verified career'):
            NativeAttributeCheckout(self.ledger, self.registry, [self.limits, self.limits])

    def test_opt_in_http_checkout_and_rejected_orders(self):
        server=ResearchServer(0,profile_store=self.root/'profile',session_update=True,
            reward_ledger=self.root/'vc.sqlite3',vc_probe=True,attribute_prices=True,
            career_registration_db=self.root/'registry.sqlite3',career_registration_operation='build',
            attribute_purchase_limits=self.limits)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        def post(path,body):
            conn=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
            try:
                conn.request('POST',path,body)
                response=conn.getresponse();return response.status,response.read()
            finally:conn.close()
        try:
            status,body=post('/Session/update',b'')
            self.assertIn(b'/research/attribute-purchase\0',gzip.decompress(body))
            for _ in range(2):
                status,body=post('/research/attribute-purchase',checkout(self.career_id,[(6,0,1)]))
                self.assertEqual(status,200)
                self.assertEqual(struct.unpack_from('>I',gzip.decompress(body),8)[0],0x504521A8)
            status,body=post('/research/attribute-purchase',checkout(self.career_id,[(6,1,7)]))
            self.assertEqual(status,200)
            self.assertEqual(struct.unpack_from('>I',gzip.decompress(body),8)[0],0x0BADC0DE)
            self.assertEqual(self.ledger.balance(ACCOUNT),99900)
        finally:
            server.shutdown();server.server_close();thread.join(5)
