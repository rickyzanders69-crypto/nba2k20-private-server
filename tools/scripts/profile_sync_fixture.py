"""Opt-in loopback profile response fixtures, not complete online authentication.

Framing was accepted in the recorded PC build. Arbitrary bundles and gameplay
semantics remain unverified. No credential validation, upload persistence or game writes.
"""
import gzip
import struct

from tools.scripts.profile_bundle import inspect_profile_bundle
from tools.scripts.service_fixture import _build_entries

SUCCESS = 0x504521A8
ROUTES = {'/Session/login', '/research/account-data',
          '/research/userdata-enumerate', '/research/userdata-download'}


def result_records(value=SUCCESS):
    return struct.pack('>IIII', 0xE3920695, 0x1423ADD2, value, 0)


def qword(field, value):
    return struct.pack('>IIQ', field, 0x3D9E5089, value)


class ProfileSyncFixture:
    def __init__(self, bundle, *, session_update=False, upload_probe=False):
        self.routes = frozenset(ROUTES | ({'/Session/update'} if session_update else set()))
        self.upload_probe = upload_probe
        if upload_probe:
            self.routes = (self.routes - {'/research/userdata-download'}) | {'/research/userdata-upload'}
        self.bundle = bytes(bundle)
        report = inspect_profile_bundle(self.bundle, verify_checksums=True)
        if report['section_count'] != 1 or report['sections'][0]['section_id'] != '01b49992':
            raise ValueError('expected exactly one online userdata section')

    def response(self, path, port):
        """Return (metadata length, body); gzip is a protocol envelope."""
        if path not in self.routes:
            raise ValueError('unknown profile fixture route')
        if not 1 <= port <= 65535:
            raise ValueError('invalid loopback port')
        records = result_records()
        payload = b''
        if path == '/Session/login':
            entries = ((0x010A933A, '/research/account-data'),
                       (0x8C8B8BF4, '/research/userdata-enumerate'),
                       (0xCA7A1109, '/research/userdata-download'))
            if self.upload_probe:
                entries = entries[:2] + ((0x8290B650, '/research/userdata-upload'),)
            catalog = _build_entries(tuple((key, f'http://127.0.0.1:{port}{uri}'.encode())
                                           for key, uri in entries))
            records += qword(0xDA780E45, 1)
            records += struct.pack('>IIii', 0xB5017D25, 0x36182E83, 0, len(catalog))
            payload = catalog
        elif path == '/Session/update':
            # Shared completion handler requires a nonzero key; omit optional
            # catalog so renewal does not replace the installed service table.
            records += qword(0xDA780E45, 1)
        elif path == '/research/userdata-enumerate':
            records += qword(0xBCA73CB1, 0 if self.upload_probe else 1)
            if not self.upload_probe:
                records += qword(0x38144069, len(self.bundle))
                records += qword(0xCAB9AB81, 1)
        elif path == '/research/userdata-upload':
            # Transport probe only: no retained upload and never SUCCESS.
            records = result_records(0x0BADC0DE)
        elif path == '/research/userdata-download':
            records += qword(0x53D25BE9, len(self.bundle))
        metadata = gzip.compress(records + bytes(16) + payload, mtime=0)
        body = metadata + (self.bundle if path == '/research/userdata-download' else b'')
        return len(metadata), body
