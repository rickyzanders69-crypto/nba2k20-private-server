import json
from pathlib import Path
import struct
import tempfile
import unittest
from server.mycareer.park_rank import load_rank_grant, rank_unlocks
from tools.scripts.native_park_rank import apply_rank_grant, apply_rank_unlocks, GETTER, UNLOCK_GETTER

class ParkRankTests(unittest.TestCase):
    def test_native_wheels_rewards_follow_shared_rank_boundaries(self):
        requirements = [0] * 70
        # Native Wheels vehicle eligibility reads rewards 41 through 44.
        for index, rank in ((41,5), (42,8), (43,14), (44,16)):
            requirements[index] = 1 | (rank << 1)
            self.assertEqual(rank_unlocks(rank-1,requirements)[index],0)
            self.assertEqual(rank_unlocks(rank,requirements)[index],1)
        self.assertTrue(all(rank_unlocks(16,requirements)[i] for i in range(41,45)))

    def test_rank_threshold_boundaries_and_unrelated_rewards(self):
        requirements = [0] * 70
        requirements[64] = 1 | (10 << 1)
        requirements[4] = 1 | (3 << 1) | 64 | (12 << 7)
        for rank in range(17):
            flags = rank_unlocks(rank, requirements)
            self.assertEqual(flags[64], int(rank >= 10))
            self.assertEqual(flags[4], int(3 <= rank < 12))
            self.assertNotIn(5, flags)
        for bad in (-1, 17, True):
            with self.assertRaises(ValueError):rank_unlocks(bad, requirements)

    def test_unlock_adapter_preserves_unrelated_flags_and_reloads(self):
        target = 100000
        memory = {0x1152900:UNLOCK_GETTER, 0x59E8F98:struct.pack('<Q', target)}
        for i in range(70):memory[0x6644DF4+i*16] = struct.pack('<I', 21 if i in (64,65,66) else 0)
        flags = bytearray(70); flags[5] = 1
        writes = []
        def read(address, size):
            if target+0x124C8 <= address < target+0x124C8+70:
                offset=address-target-0x124C8
                return bytes(flags[offset:offset+size])
            return memory[address][:size]
        def write(address, data):
            writes.append(address); flags[address-target-0x124C8] = data[0]
        self.assertTrue(apply_rank_unlocks(read,write,0,16))
        self.assertEqual(writes,[target+0x124C8+i for i in (64,65,66)])
        self.assertEqual(flags[5],1)
        self.assertFalse(apply_rank_unlocks(read,write,0,16))
        self.assertTrue(apply_rank_unlocks(read,write,0,9))
        self.assertEqual(list(flags[64:67]),[0,0,0])
        memory[0x1152900]=bytes(19)
        with self.assertRaises(ValueError):apply_rank_unlocks(read,write,0,16)

    def test_durable_owner_policy(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'rank.json'
            path.write_text(json.dumps(dict(version=1,owner='one',rank=16)))
            self.assertEqual(load_rank_grant(path,'one'),16)
            with self.assertRaises(ValueError):load_rank_grant(path,'two')
            path.write_text(json.dumps(dict(version=1,owner='one',rank=True)))
            with self.assertRaises(ValueError):load_rank_grant(path,'one')

    def test_reapply_on_new_profile_and_preserve_other_bytes(self):
        memory={0x105E820:GETTER,0x28BF2F8:struct.pack('<I',0x36927420),
                0x59DB2A0:struct.pack('<Q',100),124:struct.pack('<Q',200),
                416:struct.pack('<Q',1000),1419:b'\0'}
        writes=[]
        def read(address,size):return memory[address][:size]
        def write(address,data):writes.append((address,data));memory[address]=data
        self.assertTrue(apply_rank_grant(read,write,0,16))
        self.assertFalse(apply_rank_grant(read,write,0,16))
        memory[416]=struct.pack('<Q',2000);memory[2419]=b'\0'
        self.assertTrue(apply_rank_grant(read,write,0,16))
        self.assertEqual(writes,[(1419,b'\x10'),(2419,b'\x10')])
        memory[0x105E820]=bytes(16)
        with self.assertRaises(ValueError):apply_rank_grant(read,write,0,16)
        self.assertEqual(len(writes),2)
