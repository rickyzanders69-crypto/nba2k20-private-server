import struct
import unittest
from server.world.hello import ENVELOPE
from server.world.movement import decode_movement,MOVEMENT


class MovementTests(unittest.TestCase):
    def test_native_sender_fixture_signed_coordinates_state_and_flags(self):
        # Native sender instructions independently reproduced this synthetic
        # payload, including its zero-heading quantization to byte 128.
        body=bytes.fromhex('ff9c00c8fed480123456780067ff')
        sample=decode_movement(ENVELOPE.pack(30,MOVEMENT,13)+body,13)
        self.assertEqual((sample.x,sample.y,sample.z),(-100,200,-300))
        self.assertEqual((sample.heading_byte,sample.state_code,sample.auxiliary_code,sample.flags),
                         (128,0x12345678,0x67,255))
        self.assertNotIn('-300',repr(sample))

    def test_exact_framing_and_authenticated_machine_required(self):
        body=struct.pack('>hhhBIHB',32767,-32768,0,128,0,0,0)
        packet=ENVELOPE.pack(30,MOVEMENT,13)+body
        for expected in (0,True,-1,2**64,14):
            with self.assertRaises(ValueError):decode_movement(packet,expected)
        for invalid in (packet[:-1],packet+b'x',ENVELOPE.pack(29,MOVEMENT,13)+body,
                        ENVELOPE.pack(30,0xc1446436,13)+body):
            with self.assertRaises(ValueError):decode_movement(invalid,13)
