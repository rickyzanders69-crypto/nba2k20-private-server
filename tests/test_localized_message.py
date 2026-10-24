import io
from pathlib import Path
import tempfile
import unittest
import warnings
import zipfile
from unittest.mock import patch

from tools.scripts.find_localized_message import locate


class LocalizedMessageTests(unittest.TestCase):
    def archive(self, data, *, duplicate=False):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("TEXT.VCLOCALIZEDATA", data)
            if duplicate:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", UserWarning)
                    archive.writestr("TEXT.VCLOCALIZEDATA", data)
        return stream.getvalue()

    def test_embedded_segment_exact_strings_and_input_preserved(self):
        text = "Synthetic online message"
        raw = (text + "\0prefix " + text + "\0" + text + "\0").encode("utf-16-le")
        archive = self.archive(raw)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "container"
            original = b"HEADER" + archive + b"TAIL"
            path.write_bytes(original)
            result = locate(path, 6, len(archive), text)
            self.assertEqual(result["resource_byte_offsets"], [0, len(raw)-len((text+"\0").encode("utf-16-le"))])
            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(list(Path(directory).iterdir()), [path])

    def test_compressed_resource_limit_checked_before_read(self):
        archive = self.archive(bytes(4096))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "container"; path.write_bytes(archive)
            with patch("tools.scripts.find_localized_message.MAX_RESOURCE", 128):
                with self.assertRaises(ValueError): locate(path, 0, len(archive), "test")

    def test_duplicate_member_and_truncated_segment_rejected(self):
        archive = self.archive(b"test", duplicate=True)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "container"; path.write_bytes(archive)
            with self.assertRaises(ValueError): locate(path, 0, len(archive), "test")
            with self.assertRaises(ValueError): locate(path, 1, len(archive), "test")

    def test_suffix_and_unaligned_bytes_do_not_match(self):
        raw = b"X" + "test\0".encode("utf-16-le")
        archive = self.archive(raw)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "container"; path.write_bytes(archive)
            self.assertEqual(locate(path, 0, len(archive), "test")["match_count"], 0)
