"""Read-only native catalog price section; does not grant/equip/purchase items.

Content is loaded privately from the user's installed build, never bundled here.
The native cache consumer reads A6B5B9F8 and BF8684DD, then parses inflated JSON.
Layout and equipment-definition bindings have separate compatibility gates.
"""
import gzip
import re
import json
from pathlib import Path
import struct
import zlib
from types import MappingProxyType

from tools.scripts.profile_sync_fixture import qword, result_records
from tools.scripts.response_fixture import inspect_response_fixture, _unwrap

MAX_CATALOG_BYTES = 262144
MAX_ITEMS = 2048
QUERY = 0x952EF509
SAVE_ID = 0xD5E5F21D
INCLUDE = 0x6149DF8B
SWAGS_PAGE = 'PAGE:TKWORLD_PARK_CLOTHING_STORE'
SHOES_PAGE = 'PAGE:TKWORLD_FOOT_LOCKER'
NBA_PAGE = 'PAGE:TKWORLD_NBA_STORE'
TATTOOS_PAGE = 'PAGE:TKWORLD_TATTOO_PARLOR'
WHEELS_PAGE = 'PAGE:TKWORLD_WHEELZ_STORE'


def valid_layout_image(path):
    if not isinstance(path,str):return False
    if path.startswith('store/image/'):
        return bool(re.fullmatch(r'store/image/[A-Za-z0-9_.-]+',path)) and '..' not in path
    return bool(re.fullmatch(r'(?:store/thumbnails|shoes/win64/thumbnail)/[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*\.iff',path))


class NativeStoreCatalog:
    def __init__(self, path, *, page=SWAGS_PAGE, shoe_store=False, nba_store=False, tattoo_store=False, wheels_store=False):
        if page not in (SWAGS_PAGE, SHOES_PAGE, NBA_PAGE, TATTOOS_PAGE, WHEELS_PAGE):
            raise ValueError('catalog page not supported')
        self.page = page
        if type(shoe_store) is not bool or (shoe_store and page != SWAGS_PAGE):
            raise ValueError('invalid shoe store configuration')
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
        self.tattoo_ids = frozenset(item['item_id'] for item in items if zlib.crc32(TATTOOS_PAGE.encode()) in item['tag_crcs'])
        self.wheels_ids = frozenset(item['item_id'] for item in items if zlib.crc32(WHEELS_PAGE.encode()) in item['tag_crcs'])
        self.prices = MappingProxyType({item['item_id']: item['price'] for item in items})
        self._responses = {page: self._response}
        if type(nba_store) is not bool or type(tattoo_store) is not bool or type(wheels_store) is not bool:
            raise ValueError('invalid NBA store configuration')
        for enabled,store_page in ((shoe_store,SHOES_PAGE),(nba_store,NBA_PAGE),(tattoo_store,TATTOOS_PAGE),(wheels_store,WHEELS_PAGE)):
            if not enabled:continue
            shoe_tag = zlib.crc32(store_page.encode('ascii'))
            shoes = [item for item in items if shoe_tag in item['tag_crcs']]
            if not shoes:
                raise ValueError('shoe store requires reviewed shoe items')
            expanded = json.dumps(shoes, separators=(',', ':'), ensure_ascii=True).encode() + b'\0'
            compressed = zlib.compress(expanded)
            records = result_records() + qword(0x80592DD9, 1) + qword(0xBF8684DD, len(expanded))
            records += struct.pack('>IIII', 0xA6B5B9F8, 0x36182E83, 0, len(compressed))
            self._responses[store_page] = gzip.compress(records + bytes(16) + compressed, mtime=0)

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
            if field in fields or field not in {QUERY, SAVE_ID, INCLUDE}:
                raise ValueError('unexpected store request fields')
            fields[field] = record
        if set(fields) != {QUERY, SAVE_ID, INCLUDE}:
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
        if page not in self._responses:
            raise ValueError('catalog page not supported')
        for field, kind, fmt in ((SAVE_ID, 'unsigned-qword', '>Q'),
                                 (INCLUDE, 'boolean-dword', '>I')):
            record = fields[field]
            if record['kind'] != kind:
                raise ValueError('invalid store request type')
            value = struct.unpack_from(fmt, raw, record['offset'] + 8)[0]
            if (field == SAVE_ID and value == 0) or (field == INCLUDE and value != 1):
                raise ValueError('invalid store request value')
        return self._responses[page]


class NativeStoreLayout:
    """Native directory pages only; no equipment or ownership mutations."""
    def __init__(self, path):
        with Path(path).open('rb') as source:
            content = source.read(MAX_CATALOG_BYTES + 1)
        if len(content) > MAX_CATALOG_BYTES:
            raise ValueError('layout exceeds bound')
        layout = json.loads(content)
        if (not isinstance(layout, dict) or not {'version', 'SWAGS'} <= set(layout)
                or set(layout) - {'version', 'SWAGS', 'FOOTLOCKER', 'NBASTORE', 'TATTOOS', 'WHEELZ'}):
            raise ValueError('unsupported layout roots')
        version = layout['version']
        if type(version) is not int or not 1 <= version <= 0x7FFFFFFF:
            raise ValueError('invalid layout version')
        pages = layout['SWAGS']
        if 'WHEELZ' in layout:
            validate_wheels_layout(layout['WHEELZ'])
        if not isinstance(pages, list) or not 1 <= len(pages) <= 16:
            raise ValueError('invalid layout pages')
        for store_root in ('FOOTLOCKER','NBASTORE','TATTOOS'):
            if store_root not in layout:continue
            extra=layout[store_root]
            if not isinstance(extra,list) or not 1<=len(extra)<=16:
                raise ValueError('invalid store layout pages')
            pages=pages+extra
        for rows in pages:
            if not isinstance(rows, list) or not 1 <= len(rows) <= 16:
                raise ValueError('invalid layout rows')
            for cells in rows:
                if not isinstance(cells, list) or not 1 <= len(cells) <= 8:
                    raise ValueError('invalid layout cells')
                for cell in cells:
                    if not isinstance(cell, dict) or set(cell) != {
                            'cell_size', 'store_type', 'description', 'title', 'flag', 'tag', 'logo_guid'}:
                        raise ValueError('invalid layout cell fields')
                    if any(not isinstance(value, str) or len(value) > 256 or '\0' in value
                           for value in cell.values()):
                        raise ValueError('invalid layout cell text')
                    if cell['cell_size'] != 'TWO_BY_ONE' or cell['flag'] != 'NONE':
                        raise ValueError('unsupported native layout cell')
                    if cell['store_type'] not in {'SWAG_PREMIUM_SHIRTS', 'SWAG_PANTS_AND_SHORTS', 'SWAG_2KCOLLECTION', 'TATTOOS'}:
                        raise ValueError('unsupported layout store type')
                    if not cell['tag'].startswith('STORE_CATEGORY:') or not valid_layout_image(cell['logo_guid']):
                        raise ValueError('invalid layout binding')
        raw = json.dumps(layout, separators=(',', ':'), ensure_ascii=True).encode() + b'\0'
        if len(raw) > MAX_CATALOG_BYTES:
            raise ValueError('layout exceeds bound')
        blob = zlib.compress(raw)
        records = result_records() + qword(0x6CB1BD26, len(raw))
        records += struct.pack('>IIII', 0xE1E79306, 0x36182E83, 0, len(blob))
        self._response = gzip.compress(records + bytes(16) + blob, mtime=0)
        self.page_count = len(pages)
        self.version = version

    def response(self, request):
        if len(request) > 65536:
            raise ValueError('layout request exceeds bound')
        raw, _ = _unwrap(request)
        if len(raw) != 48 or raw[-16:] != bytes(16):
            raise ValueError('invalid layout request framing')
        fields = {}
        for offset in (0, 16):
            field, marker, value = struct.unpack_from('>IIQ', raw, offset)
            if field in fields or marker != 0x3D9E5089:
                raise ValueError('invalid layout request fields')
            fields[field] = value
        if set(fields) != {SAVE_ID, 0xF821A709} or fields[SAVE_ID] == 0 or fields[0xF821A709] > 0xFFFFFFFF:
            raise ValueError('invalid layout request values')
        return self._response


def validate_wheels_layout(pages):
    """Keep the native Wheels hierarchy nonempty before client selection."""
    if not isinstance(pages, list) or not 1 <= len(pages) <= 16:
        raise ValueError('invalid Wheels pages')
    def cell(value, depth=0):
        required = {'cell_size','cell_type','store_type','description','title','flag','tag','logo_guid'}
        if not isinstance(value, dict) or set(value) not in (required, required | {'children'}):
            raise ValueError('invalid Wheels cell')
        if any(not isinstance(value[k], str) or len(value[k]) > 256 or '\0' in value[k] for k in required):
            raise ValueError('invalid Wheels text')
        if (value['cell_size'] != 'ONE_BY_ONE' or value['cell_type'] != 'TAG'
                or value['store_type'] != 'WHEELZ' or value['flag'] != 'NONE'
                or not value['tag'].startswith(('PAGE:', 'STORE_CATEGORY:'))
                or not (re.fullmatch(r'[A-Za-z0-9_]+', value['logo_guid']) or valid_layout_image(value['logo_guid']))):
            raise ValueError('invalid Wheels binding')
        if 'children' in value:
            children = value['children']
            if depth >= 2 or not isinstance(children, list) or not 1 <= len(children) <= 16:
                raise ValueError('invalid Wheels children')
            for child in children: cell(child, depth + 1)
    for rows in pages:
        if not isinstance(rows, list) or not 1 <= len(rows) <= 16:
            raise ValueError('invalid Wheels rows')
        for cells in rows:
            if not isinstance(cells, list) or not 1 <= len(cells) <= 8:
                raise ValueError('invalid Wheels cells')
            for value in cells: cell(value)


def validate_wheels_catalog_binding(catalog_path, layout_path):
    """Do not expose vehicle tabs whose native category has no products."""
    with Path(catalog_path).open('rb') as source: raw = source.read(MAX_CATALOG_BYTES + 1)
    with Path(layout_path).open('rb') as source: layout_raw = source.read(MAX_CATALOG_BYTES + 1)
    if max(len(raw), len(layout_raw)) > MAX_CATALOG_BYTES:
        raise ValueError('Wheels binding exceeds bound')
    items = json.loads(raw)
    pages = json.loads(layout_raw).get('WHEELZ')
    validate_wheels_layout(pages)
    page_tag = zlib.crc32(WHEELS_PAGE.encode())
    wheels = [item for item in items if page_tag in item['tag_crcs']]
    def check(cell):
        tag = zlib.crc32(cell['tag'].encode())
        if not any(tag in item['tag_crcs'] for item in wheels):
            raise ValueError('empty Wheels category')
        for child in cell.get('children', []): check(child)
    for rows in pages:
        for cells in rows:
            for cell in cells: check(cell)


def validate_tattoo_layout_binding(catalog_path,layout_path):
    """Reject the missing-active-cell configuration seen in the native crash."""
    with Path(layout_path).open('rb') as source:layout_raw=source.read(MAX_CATALOG_BYTES+1)
    with Path(catalog_path).open('rb') as source:catalog_raw=source.read(MAX_CATALOG_BYTES+1)
    if max(len(layout_raw),len(catalog_raw))>MAX_CATALOG_BYTES:raise ValueError('tattoo binding exceeds bound')
    layout=json.loads(layout_raw);items=json.loads(catalog_raw)
    pages=layout.get('TATTOOS')
    if not isinstance(pages,list) or not pages:raise ValueError('tattoo browsing requires native tattoo layout')
    page_tag=zlib.crc32(TATTOOS_PAGE.encode())
    tattoos=[item for item in items if page_tag in item['tag_crcs']]
    bound=set()
    for rows in pages:
        for cells in rows:
            for cell in cells:
                if cell['store_type']!='TATTOOS':raise ValueError('invalid tattoo cell type')
                category=zlib.crc32(cell['tag'].encode())
                members=[item['item_id'] for item in tattoos if category in item['tag_crcs']]
                if not members:raise ValueError('empty tattoo category')
                bound.update(members)
    if not tattoos or bound!={item['item_id'] for item in tattoos}:
        raise ValueError('unbound tattoo catalog items')
