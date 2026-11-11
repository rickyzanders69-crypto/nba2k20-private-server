"""Prepare skateboard browsing from installed Wheels product identities."""
import copy
from pathlib import PurePosixPath
import re
import zlib

from server.stores.catalog import WHEELS_PAGE, valid_layout_image


def vehicle_binding(name):
    """Native thumbnail families and their installed Wheels layout tags."""
    parts = name.split('_')
    family, part = parts[:2] if len(parts) >= 2 else ('', '')
    if family == 'HOVERBOARD' and name == 'HOVERBOARD_01':
        return 'HOVERBOARD', 'HOVER_BOARD', 0x17
    if family in ('SCOOTER', 'SCOOTERRAZOR'):
        mapping = {'FRAME': ('BODY', 0x17), '01': ('BODY', 0x17),
                   'GRIP': ('HANDLE_BAR', 0x1a), 'WHEEL': ('WHEEL', 0x18)}
        if part in mapping:
            tag, flag = mapping[part]
            return 'SCOOTER', 'SCOOTER_' + tag, flag
    if family == 'SKATEBOARD' and part in ('FRAME', 'WHEEL'):
        return 'SKATEBOARD', 'SKATEBOARD_' + ('BODY' if part == 'FRAME' else 'WHEEL'), (0x17 if part == 'FRAME' else 0x18)
    if family in ('CRUISER', 'BMX', 'LOWRIDER'):
        prefix = {'CRUISER': 'BC', 'BMX': 'BMX', 'LOWRIDER': 'LR'}[family]
        mapping = {'FRAME': ('FRAMES', 0x17), 'WHEEL': ('WHEELS', 0x18),
                   'SEAT': ('SEATS', 0x19), 'BAR': ('HANDLE_BARS', 0x1a),
                   'FORK': ('FORKS' if family == 'LOWRIDER' else 'ACCESSORIES', 0x1b),
                   'FENDER': ('FENDERS' if family == 'LOWRIDER' else 'ACCESSORIES', 0x1c),
                   'SISSYBAR': ('ACCESSORIES', 0x1d), 'TIRE': ('ACCESSORIES', 0x1e),
                   'SPROCKET': ('ACCESSORIES', 0x1f)}
        if part in mapping:
            tag, flag = mapping[part]
            return family, prefix + '_' + tag, flag
    raise ValueError('unsupported Wheels product family')


def extend_wheels_catalog(catalog, products):
    if not isinstance(products, list) or not 1 <= len(products) <= 512:
        raise ValueError('bounded Wheels products required')
    result = copy.deepcopy(catalog)
    seen = {item['item_id'] for item in result}
    for product in products:
        thumbnail = product.get('thumbnail')
        if not valid_layout_image(thumbnail):
            raise ValueError('installed Wheels thumbnail required')
        name = PurePosixPath(thumbnail).stem
        if not re.fullmatch(r'[A-Z0-9_]+', name):
            raise ValueError('invalid Wheels equipment name')
        family, category, part_flag = vehicle_binding(name)
        identity = product.get('item_id')
        if (type(identity) is not int or identity in seen
                or product.get('embedded_item_id') != identity
                or zlib.crc32(name.encode()) != identity
                or product.get('flags') != 0x30000 | part_flag):
            raise ValueError('unverified Wheels product')
        seen.add(identity)
        page = {'CRUISER': 'BEACH_CRUISER', 'BMX': 'BMX_BIKE', 'LOWRIDER': 'LOW_RIDER'}.get(family, family)
        tags = ['TYPE:STORE', WHEELS_PAGE, 'PAGE:' + page, 'STORE_CATEGORY:' + category]
        if family in ('CRUISER', 'BMX', 'LOWRIDER') and not category.endswith('_FRAMES'):
            tags.append('STORE_CATEGORY:' + category.split('_', 1)[0] + '_PARTS')
        result.append(dict(_item_id=identity, item_id=identity, _type='STORE', price=0,
                           cname=name, tag_crcs=[zlib.crc32(tag.encode()) for tag in tags]))
    return result


def extend_skateboard_catalog(catalog, products):
    if not isinstance(products, list) or not 1 <= len(products) <= 128:
        raise ValueError('bounded skateboard products required')
    result = copy.deepcopy(catalog)
    seen = {item['item_id'] for item in result}
    for product in products:
        thumbnail = product.get('thumbnail')
        if not valid_layout_image(thumbnail):
            raise ValueError('installed skateboard thumbnail required')
        name = PurePosixPath(thumbnail).stem
        match = re.fullmatch(r'SKATEBOARD_(FRAME|WHEEL)_[A-Z0-9_]+', name)
        identity = product.get('item_id')
        if (not match or type(identity) is not int or identity in seen
                or product.get('embedded_item_id') != identity
                or zlib.crc32(name.encode()) != identity
                or product.get('flags') != (0x30017 if match[1] == 'FRAME' else 0x30018)):
            raise ValueError('unverified skateboard product')
        seen.add(identity)
        category = 'SKATEBOARD_BODY' if match[1] == 'FRAME' else 'SKATEBOARD_WHEEL'
        tags = ['TYPE:STORE', WHEELS_PAGE, 'PAGE:SKATEBOARD', 'STORE_CATEGORY:' + category]
        result.append(dict(_item_id=identity, item_id=identity, _type='STORE', price=0,
                           cname=name, tag_crcs=[zlib.crc32(tag.encode()) for tag in tags]))
    return result
