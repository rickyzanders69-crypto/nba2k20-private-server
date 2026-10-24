import io
from pathlib import Path
import tempfile
import unittest
import warnings
import zipfile
from unittest.mock import patch

from tools.scripts.find_localized_message import locate, resolve_grouped_ids
import struct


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


class GroupedIndexTests(unittest.TestCase):
    def data(self):
        data = bytearray(128)
        struct.pack_into("<I", data, 0, 8)
        for slot in range(8):
            struct.pack_into("<I", data, 4+slot*4, slot+1)
            data[36+slot*3:39+slot*3] = (0).to_bytes(3,"little")
        struct.pack_into("<II", data, 64, 1, 0x8741C8BD)
        data[100:103] = (2).to_bytes(3,"little")
        return data + "A\0B\0".encode("utf-16-le")

    def test_grouped_ids_and_shared_text_offsets(self):
        result = resolve_grouped_ids(self.data(), [128,132], 0, 128)
        self.assertEqual(result["entry_count"], 9)
        self.assertEqual(result["matches"][1]["lookup_ids"], ["8741c8bd"])
        self.assertEqual(len(result["matches"][0]["lookup_ids"]), 8)

    def test_invalid_index_order_rejected(self):
        data=self.data();struct.pack_into("<I",data,12,1)
        with self.assertRaises(ValueError):resolve_grouped_ids(data,[132],0,128)

    def test_out_of_bounds_text_offset_rejected(self):
        data=self.data();data[100:103]=bytes([255])*3
        with self.assertRaises(ValueError):resolve_grouped_ids(data,[132],0,128)

    def test_missing_final_block_rejected(self):
        data=self.data();struct.pack_into("<I",data,64,8)
        for slot in range(8):
            struct.pack_into("<I",data,68+slot*4,slot+9)
            data[100+slot*3:103+slot*3]=bytes(3)
        with self.assertRaises(ValueError):resolve_grouped_ids(data,[128],0,128)
