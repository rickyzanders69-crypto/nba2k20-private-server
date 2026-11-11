import struct
import gzip
import unittest
from server.mycareer.badge_updates import parse_badge_changes, NAME, PREVIOUS, TARGET, COMMON, SAVE_ID


def request():
    records=[struct.pack('>IIQ',f,0x3d9e5089,3 if f==SAVE_ID else 1) for f in sorted(COMMON)]
    records += [struct.pack('>IIII',f,0x1423add2,v,0) for f,v in ((NAME,123),(PREVIOUS,456),(TARGET,789))]
    return b''.join(records)+bytes(16)


class BadgeUpdateTests(unittest.TestCase):
    def test_native_delta_shape_and_compression(self):
        self.assertEqual(parse_badge_changes(request()),(3,[(123,456,789)]))
        self.assertEqual(parse_badge_changes(gzip.compress(request())),(3,[(123,456,789)]))

    def test_reject_mixed_types_unbounded_and_duplicate_changes(self):
        for raw in (request()[:-1],b'x'*16385,
                    request().replace(struct.pack('>II',NAME,0x1423add2),struct.pack('>II',NAME,0x3d9e5089)),
                    request()[:-16]+request()[64:-16]+bytes(16)):
            with self.assertRaises(ValueError):parse_badge_changes(raw)
