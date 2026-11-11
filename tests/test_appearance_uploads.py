import hashlib
import http.client
import io
import struct
import tempfile
import threading
import unittest
import zipfile
import zlib

from server.appearance_uploads import LocalAppearanceUploads, parse_appearance_upload


def metadata(kind, category, size):
    return (struct.pack('>IIII', 0x28C55C06, 0x1423ADD2, kind, 0) +
            struct.pack('>IIQ', 0x53D25BE9, 0x3D9E5089, size) +
            struct.pack('>IIII', 0xC07F858D, 0x1423ADD2, category, 0) + bytes(16))


def png():
    def chunk(kind, body):
        return struct.pack('>I', len(body)) + kind + body + struct.pack('>I', zlib.crc32(kind + body))
    return (b'\x89PNG\r\n\x1a\n' +
            chunk(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 6, 0, 0, 0)) +
            chunk(b'IDAT', zlib.compress(bytes(5))) + chunk(b'IEND', b''))


class AppearanceUploadsTests(unittest.TestCase):
    def test_native_tattoo_archive_requires_matching_body_group(self):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, 'w') as archive:
            archive.writestr('ChestTattoo.TXTR', b'PK\x03\x04native-texture')
        payload = stream.getvalue()
        self.assertEqual(parse_appearance_upload(metadata(0x7DA2DCD5, 0x272986AA, len(payload)), payload), 'tattoo-texture')
        with self.assertRaises(ValueError):
            parse_appearance_upload(metadata(0x8EB8DB84, 0x272986AA, len(payload)), payload)

    def test_image_upload_does_not_replace_the_profile(self):
        from server.research_server import ResearchServer
        from tests.test_profile_sync_server import synthetic_bundle
        with tempfile.TemporaryDirectory() as directory:
            server = ResearchServer(0, profile_store=directory, appearance_uploads=True)
            original = synthetic_bundle()
            server.profile_store.put(original)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
            try:
                payload = png()
                request = metadata(0x7DA2DCD5, 0x272986AA, len(payload))
                connection.request('POST', '/research/userdata-upload', request + payload,
                                   {'VCFIELDLIST_SIZE': str(len(request))})
                response = connection.getresponse()
                self.assertEqual(response.status, 200)
                self.assertTrue(response.read())
                self.assertEqual(server.profile_store.read(), original)
                self.assertEqual(server.appearance_uploads.read(hashlib.sha256(payload).hexdigest()), payload)
            finally:
                connection.close()
                server.shutdown()
                server.server_close()
                thread.join(5)

    def test_arm_texture_survives_storage_reopen_and_retry(self):
        payload = png()
        request = metadata(0x7DA2DCD5, 0x272986AA, len(payload))
        with tempfile.TemporaryDirectory() as directory:
            first = LocalAppearanceUploads(directory).put(request, payload)
            reopened = LocalAppearanceUploads(directory)
            self.assertEqual(reopened.read(hashlib.sha256(payload).hexdigest()), payload)
            self.assertEqual(reopened.put(request, payload), first)

    def test_corrupt_png_and_declared_size_are_rejected(self):
        payload = png()
        request = metadata(0x7DA2DCD5, 0x272986AA, len(payload))
        for corrupted in (payload[:-1] + b'x', payload + b'x'):
            with self.assertRaises(ValueError):parse_appearance_upload(request, corrupted)

    def test_archive_paths_are_never_accepted(self):
        for name in ('../escape.TXTR', '/absolute.TXTR', 'nested/item.TXTR'):
            stream = io.BytesIO()
            with zipfile.ZipFile(stream, 'w') as archive:archive.writestr(name, b'data')
            payload = stream.getvalue()
            with self.assertRaises(ValueError):
                parse_appearance_upload(metadata(0x4B4FB1AE, 0x2468CC9B, len(payload)), payload)

    def test_native_character_archive_is_supported(self):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, 'w') as archive:
            archive.writestr('neighborhood_body_color.TXTR', b'texture')
        payload = stream.getvalue()
        self.assertEqual(parse_appearance_upload(metadata(0x4B4FB1AE, 0x2468CC9B, len(payload)), payload), 'zip')

    def test_main_profile_is_not_misclassified_as_an_image(self):
        with self.assertRaises(ValueError):
            parse_appearance_upload(metadata(0xCDBD175E, 0x7EE096E5, 4), b'BNH"')
