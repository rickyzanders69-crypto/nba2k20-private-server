import gzip
import hashlib
import http.client
from pathlib import Path
import struct
import tempfile
import threading
import unittest
from unittest.mock import patch

from server.profile_store import LocalProfileStore
from server.research_server import ResearchServer
from tools.scripts.profile_sync_fixture import ProfileSyncFixture
from tests.test_profile_sync_server import synthetic_bundle


def second_bundle():
    import binascii
    data=bytearray(synthetic_bundle());data[84:]=b'VERSION2'
    struct.pack_into('<I',data,60,binascii.crc32(b'VERSION2$!/UiZ133tHax0r@SRSLY!'))
    return bytes(data)


class ProfileStoreTests(unittest.TestCase):
    def test_restart_recovery_and_previous_revision_retained(self):
        with tempfile.TemporaryDirectory() as directory:
            store=LocalProfileStore(directory)
            self.assertIsNone(store.read())
            first=synthetic_bundle();second=second_bundle()
            store.put(first);store.put(second)
            recovered=LocalProfileStore(directory)
            self.assertEqual(recovered.read(),second)
            self.assertEqual((Path(directory)/'objects'/(hashlib.sha256(first).hexdigest()+'.bundle')).read_bytes(),first)
            self.assertEqual(len(list((Path(directory)/'objects').glob('*.bundle'))),2)

    def test_corrupt_upload_does_not_replace_good_profile(self):
        with tempfile.TemporaryDirectory() as directory:
            store=LocalProfileStore(directory);first=synthetic_bundle();store.put(first)
            broken=bytearray(first);broken[-1]^=1
            with self.assertRaises(ValueError):store.put(broken)
            self.assertEqual(store.read(),first)
            self.assertEqual(len(list((Path(directory)/'objects').glob('*.bundle'))),1)

    def test_failed_pointer_commit_preserves_previous_revision(self):
        with tempfile.TemporaryDirectory() as directory:
            store=LocalProfileStore(directory);first=synthetic_bundle();store.put(first)
            import os
            replace=os.replace
            def fail_pointer(source,destination):
                if Path(destination).name=='current':raise OSError('simulated pointer write failure')
                return replace(source,destination)
            with patch('server.profile_store.os.replace',side_effect=fail_pointer):
                with self.assertRaises(OSError):store.put(second_bundle())
            self.assertEqual(LocalProfileStore(directory).read(),first)
            self.assertFalse(list(Path(directory).glob('.pending-*')))

    def test_corrupt_or_path_like_pointer_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            LocalProfileStore(directory)
            (Path(directory)/'current').write_bytes(b'../outside\n')
            with self.assertRaises(ValueError):LocalProfileStore(directory)

    def test_tampered_revision_is_rejected_on_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            store=LocalProfileStore(directory);first=synthetic_bundle();store.put(first)
            path=next((Path(directory)/'objects').glob('*.bundle'));path.write_bytes(b'corrupt')
            with self.assertRaises(ValueError):LocalProfileStore(directory)

    def test_fixture_cannot_acknowledge_without_commit(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture=ProfileSyncFixture(store=LocalProfileStore(directory))
            with self.assertRaises(ValueError):fixture.response('/research/userdata-upload',20218)
            with self.assertRaises(ValueError):ResearchServer(0,profile_store=directory,upload_probe=True)


class StoredProfileTransportTests(unittest.TestCase):
    def start(self,directory):
        server=ResearchServer(0,profile_store=directory,session_update=True)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        self.addCleanup(lambda:(server.shutdown(),server.server_close(),thread.join(5)))
        return server

    def post(self,server,path,body=b'',headers=None):
        connection=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
        try:
            connection.request('POST',path,body=body,headers=headers or {})
            response=connection.getresponse()
            return response.status,dict(response.getheaders()),response.read()
        finally:connection.close()

    def test_empty_upload_acknowledgement_and_restart_download_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            server=self.start(directory)
            status,_,body=self.post(server,'/research/userdata-enumerate')
            self.assertEqual(status,200)
            self.assertEqual(struct.unpack_from('>Q',gzip.decompress(body),24)[0],0)
            self.assertEqual(self.post(server,'/research/userdata-download')[0],404)
            profile=synthetic_bundle();prefix=b'PRIVATE-METADATA'
            status,headers,body=self.post(server,'/research/userdata-upload',prefix+profile,
                                         {'VCFIELDLIST_SIZE':str(len(prefix))})
            self.assertEqual(status,200)
            self.assertEqual(struct.unpack_from('>I',gzip.decompress(body),8)[0],0x504521A8)
            self.assertEqual(len(body),int(headers['VCFIELDLIST_SIZE']))
            self.assertNotIn(prefix,body)
            recovered=self.start(directory)
            status,headers,body=self.post(recovered,'/research/userdata-download')
            self.assertEqual(status,200)
            boundary=int(headers['VCFIELDLIST_SIZE'])
            self.assertEqual(body[boundary:],profile)
            self.assertEqual(struct.unpack_from('>Q',gzip.decompress(body[:boundary]),24)[0],len(profile))
            status,_,body=self.post(recovered,'/research/userdata-enumerate')
            self.assertEqual(struct.unpack_from('>Q',gzip.decompress(body),24)[0],1)
            for path in Path(directory).rglob('*'):
                if path.is_file():self.assertNotIn(prefix,path.read_bytes())

    def test_bad_boundary_and_corrupt_bundle_never_commit(self):
        with tempfile.TemporaryDirectory() as directory:
            server=self.start(directory);profile=synthetic_bundle()
            self.assertEqual(self.post(server,'/research/userdata-upload',profile)[0],400)
            self.assertEqual(self.post(server,'/research/userdata-upload',b'x'+profile,
                                       {'VCFIELDLIST_SIZE':'999999'})[0],400)
            broken=bytearray(profile);broken[-1]^=1
            self.assertEqual(self.post(server,'/research/userdata-upload',b'x'+broken,
                                       {'VCFIELDLIST_SIZE':'1'})[0],400)
            self.assertIsNone(server.profile_store.read());self.assertEqual(server.upload_commits,0)

    def test_storage_failure_returns_error_without_success_ack(self):
        with tempfile.TemporaryDirectory() as directory:
            server=self.start(directory)
            with patch.object(server.profile_store,'put',side_effect=OSError('disk failure')):
                status,_,body=self.post(server,'/research/userdata-upload',b'x'+synthetic_bundle(),
                                        {'VCFIELDLIST_SIZE':'1'})
            self.assertEqual(status,503)
            self.assertNotIn(struct.pack('>I',0x504521A8),body)
            self.assertEqual(server.upload_commits,0)
            self.assertIsNone(server.profile_store.read())
