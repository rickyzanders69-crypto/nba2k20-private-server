import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
import zipfile

from tools.scripts.install_sock_thumbnails import encode_thumbnail


class SockThumbnailTests(unittest.TestCase):
    def test_texture_metadata_matches_dds_and_output_is_repeatable(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder)/'source.png'
            Image.new('RGBA', (32, 64), (255, 255, 255, 128)).save(source)
            result = encode_thumbnail(source)
            self.assertEqual(result, encode_thumbnail(source))
        with zipfile.ZipFile(io.BytesIO(result)) as archive:
            self.assertIsNone(archive.testzip())
            metadata = json.loads('{'+archive.read('thumbnail.TXTR').decode()+'}')['thumbnail']
            dds = archive.read(metadata['Binary'])
            self.assertEqual(dds[:4], b'DDS ')
            height, width = struct.unpack_from('<II', dds, 12)
            self.assertEqual((width, height), (metadata['Width'], metadata['Height']))
            self.assertEqual(dds[84:88], b'DXT5')
            self.assertEqual(metadata['Format'], 'BC3_UNORM')
            self.assertEqual(metadata['HeaderSize'], 128)
