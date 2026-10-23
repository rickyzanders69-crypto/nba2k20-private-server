import struct
import unittest

from tools.scripts.service_fixture import build_account_service_fixture, inspect_service_fixture
from tools.scripts.response_fixture import inspect_response_fixture


class AccountServiceFixtureTests(unittest.TestCase):
    def test_known_dispatch_identifier_and_explicitly_local_route(self):
        data = build_account_service_fixture()
        self.assertEqual(inspect_service_fixture(data)["service_count"], 1)
        report = inspect_response_fixture(data)
        records = {record["field_id"]: record for record in report["records"]}
        self.assertEqual(struct.unpack_from(">I", data, records["c493acfe"]["offset"] + 8)[0],
                         0x010A933A)
        uri = records["12bbf3ab"]
        begin, length = uri["payload_offset"], uri["payload_bytes"]
        self.assertEqual(data[begin:begin+length],
                         b"http://127.0.0.1:20218/research/account-data\0")
        self.assertEqual(struct.unpack_from(">I", data, records["8bbc3f05"]["offset"] + 8)[0],
                         0xB6C95773)


if __name__ == "__main__":
    unittest.main()
