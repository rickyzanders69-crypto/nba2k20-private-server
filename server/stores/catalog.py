"""Read-only native catalog price section; does not grant/equip/purchase items.

Content is loaded privately from the user's installed build, never bundled here.
The native cache consumer reads A6B5B9F8 and BF8684DD, then parses inflated JSON.
Layout and equipment-definition bindings have separate compatibility gates.
"""
import gzip
import json
from pathlib import Path
import struct
import zlib

from tools.scripts.profile_sync_fixture import qword, result_records
from tools.scripts.response_fixture import inspect_response_fixture, _unwrap

MAX_CATALOG_BYTES = 262144
MAX_ITEMS = 2048
QUERY = 0x952EF509
ACCOUNT = 0xD5E5F21D
INCLUDE = 0x6149DF8B
SWAGS_PAGE = 'PAGE:TKWORLD_PARK_CLOTHING_STORE'


class NativeStoreCatalog:
    def __init__(self, path):
        path = Path(path)
        with path.open('rb') as source:
            content = source.read(MAX_CATALOG_BYTES + 1)
        if len(content) > MAX_CATALOG_BYTES:
            raise ValueError('catalog exceeds bound')
        items = json.loads(content)
        if not isinstance(items, list) or not 1 <= len(items) <= MAX_ITEMS:
            raise ValueError('invalid catalog item count')
        seen = set()
        for item in items:
            if not isinstance(item, dict):
                raise ValueError('invalid catalog item')
            if set(item) - {'_item_id', 'item_id', '_type', 'price', 'cname', 'tag_crcs', 'limit'}:
                raise ValueError('unsupported catalog fields')
            item_id = item.get('item_id')
            if type(item_id) is not int or not 0 < item_id <= 0xFFFFFFFF or item_id in seen:
                raise ValueError('invalid catalog item identity')
            seen.add(item_id)
            if type(item.get('_item_id')) is not int or item['_item_id'] != item_id or item.get('_type') != 'STORE':
                raise ValueError('catalog metadata identity mismatch')
            if 'limit' in item and (type(item['limit']) is not int or not 1 <= item['limit'] <= 100):
                raise ValueError('invalid catalog item limit')
            if type(item.get('price')) is not int or not 0 <= item['price'] <= 1000000:
                raise ValueError('invalid catalog price')
            name = item.get('cname')
            if not isinstance(name, str) or not 1 <= len(name) <= 128 or not all(
                    c.isascii() and (c.isalnum() or c == '_') for c in name):
                raise ValueError('invalid catalog equipment name')
            tags = item.get('tag_crcs')
            if not isinstance(tags, list) or not 1 <= len(tags) <= 64 or any(
                    type(tag) is not int or not 0 <= tag <= 0xFFFFFFFF for tag in tags):
                raise ValueError('invalid catalog tags')
        raw = json.dumps(items, separators=(',', ':'), ensure_ascii=True).encode() + b'\0'
        if len(raw) > MAX_CATALOG_BYTES:
            raise ValueError('catalog exceeds bound')
        compressed = zlib.compress(raw)
        records = result_records() + qword(0x80592DD9, 1) + qword(0xBF8684DD, len(raw))
        records += struct.pack('>IIII', 0xA6B5B9F8, 0x36182E83, 0, len(compressed))
        self._response = gzip.compress(records + bytes(16) + compressed, mtime=0)
        self.item_count = len(items)

    def response(self, request):
        if len(request) > 65536:
            raise ValueError('store request exceeds bound')
        raw, _ = _unwrap(request)
        if len(raw) > 65536:
            raise ValueError('store request exceeds bound')
        report = inspect_response_fixture(raw, allow_unterminated_wide=True)
        fields = {}
        for record in report['records']:
            field = int(record['field_id'], 16)
            if field in fields or field not in {QUERY, ACCOUNT, INCLUDE}:
                raise ValueError('unexpected store request fields')
            fields[field] = record
        if set(fields) != {QUERY, ACCOUNT, INCLUDE}:
            raise ValueError('missing store request fields')
        query = fields[QUERY]
        if query['kind'] != 'wide-string' or query['payload_bytes'] < 2:
            raise ValueError('invalid store query')
        # The final UTF-16 unit is reserved, but not written, by the native writer.
        at = query['payload_offset']
        end = at + query['payload_bytes']
        if at != report['payload_base'] or not end <= len(raw) <= end + 7:
            raise ValueError('unexpected store query payload')
        try:
            page = raw[at:at + query['payload_bytes'] - 2].decode('utf-16be')
        except UnicodeError as error:
            raise ValueError('invalid store query') from error
        if page != SWAGS_PAGE:
            raise ValueError('catalog page not supported')
        for field, kind, fmt in ((ACCOUNT, 'unsigned-qword', '>Q'),
                                 (INCLUDE, 'boolean-dword', '>I')):
            record = fields[field]
            if record['kind'] != kind:
                raise ValueError('invalid store request type')
            value = struct.unpack_from(fmt, raw, record['offset'] + 8)[0]
            if (field == ACCOUNT and value == 0) or (field == INCLUDE and value != 1):
                raise ValueError('invalid store request value')
        return self._response
