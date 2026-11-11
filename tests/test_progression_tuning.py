from contextlib import closing
import gzip
from pathlib import Path
import sqlite3
import struct
import tempfile
import unittest

from server.mycareer.progression_tuning import encode_fixed_tuning, full_attribute_allowance_packet, MAX_PERCENT, INITIAL_PERCENT
from server.mycareer.creation_potential import CreationPotential
from server.mycareer.registration import LocalCareerRegistration, SAVE_ID, QWORD
from tests.test_career_registration import request_build


def schema():
    return {'fields': [dict(offset=8, size=0x4550, child={'fields':[
        dict(id=i,offset=o,size=4,width=32,shift=0,dimensions=[[10,4]],child=None)
        for i,o in ((MAX_PERCENT,0x41b4),(INITIAL_PERCENT,0x41dc))]})]}


def baseline():
    value=bytearray(0xb518)
    for offset in (0x41b4,0x41dc):struct.pack_into('<10f',value,8+offset,*([0.7]*10))
    return bytes(value)


class ProgressionTuningTests(unittest.TestCase):
    def test_packed_fields_and_nested_strided_array(self):
        node={'fields':[dict(offset=0,size=1,width=3,shift=0),dict(offset=0,size=1,width=5,shift=3),
                       dict(offset=2,size=2,dimensions=[[2,3]],child={'fields':[dict(offset=0,size=2)]})]}
        packet=encode_fixed_tuning(node,bytes.fromhex('ad001234005678'))
        self.assertEqual(packet[:32],struct.pack('<IIQIIII',0x08e06481,0,0,0,0,0,0))
        self.assertEqual(packet[32:],bytes.fromhex('ad12345678'))

    def test_only_allowance_arrays_are_replaced(self):
        data=baseline()
        packet=full_attribute_allowance_packet(schema(),data)
        self.assertEqual(packet[32:],data[8+0x41b4:8+0x41b4+40]+struct.pack('<10f',*([1.0]*10)))
        self.assertEqual(data,baseline())
        bad=schema();bad['fields'][0]['child']['fields'][0]['dimensions']=[[9,4]]
        with self.assertRaises(ValueError):full_attribute_allowance_packet(bad,data)
        with self.assertRaises(ValueError):encode_fixed_tuning({'fields':[dict(offset=10,size=4)]},b'x')

    def test_creation_transaction_retry_and_existing_accounting(self):
        grant=CreationPotential(schema=schema(),baseline=baseline(),resolve_badge_budgets=lambda build:
            dict(FINISHING=14,SHOOTING=1,PLAYMAKING=11,DEFENSE=22))
        with tempfile.TemporaryDirectory() as directory:
            db=Path(directory)/'registry.sqlite3'
            reg=LocalCareerRegistration(db,'new-slot',creation_potential=grant)
            response=reg.register(request_build())
            raw=gzip.decompress(response)
            self.assertIn(struct.pack('>IIII',0xc7dba89b,0x36182e83,0,len(grant.packet)),raw)
            self.assertEqual(response,LocalCareerRegistration(db,'new-slot').register(request_build()))
            assigned=request_build().replace(struct.pack('>IIQ',SAVE_ID,QWORD,0),struct.pack('>IIQ',SAVE_ID,QWORD,2))
            self.assertIn(grant.packet,gzip.decompress(reg.register(assigned)))
            with closing(sqlite3.connect(db)) as conn:
                cached=conn.execute('SELECT records FROM creation_potential_responses').fetchone()[0]
            self.assertEqual(grant.refresh_tuning(cached),cached)
            old=cached[:-len(grant.packet)]+bytes(len(grant.packet))
            self.assertEqual(grant.refresh_tuning(old),cached)
            reg.complete_creation(2)
            self.assertNotIn(grant.packet,gzip.decompress(reg.register(assigned)))
            self.assertNotIn(grant.packet,gzip.decompress(reg.register(request_build())))
            bad=CreationPotential(schema=schema(),baseline=baseline(),resolve_badge_budgets=lambda build: {})
            with self.assertRaises(ValueError):LocalCareerRegistration(db,'bad-slot',creation_potential=bad).register(request_build())
            with closing(sqlite3.connect(db)) as conn:
                self.assertEqual(conn.execute('SELECT count(*) FROM registrations').fetchone()[0],1)

if __name__=='__main__':unittest.main()
