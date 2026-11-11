"""Encode a complete reviewed fixed-layout native progression tuning snapshot.

Schema and baseline are private artifacts recovered from the supported client.
This module contains neither proprietary tuning values nor process-memory access.
The typed native loader supplies the root schema; the archive header omits an
embedded type catalog. This framing has been replayed through the native reader
in an independent emulator, not executed inside the game.
"""
import math
import struct

MAX_PERCENT = 0x49616987
INITIAL_PERCENT = 0x5E31DD8F
MAX_BYTES = 1024 * 1024


def encode_fixed_tuning(schema, snapshot):
    if not isinstance(snapshot, bytes) or not 1 <= len(snapshot) <= MAX_BYTES:
        raise ValueError('bounded complete tuning snapshot required')
    visits = 0

    def encode(node, origin, depth):
        nonlocal visits
        visits += 1
        if depth > 20 or visits > 100000:
            raise ValueError('tuning schema exceeds traversal bounds')
        if not isinstance(node, dict) or not isinstance(node.get('fields'), list) or len(node['fields']) > 1000:
            raise ValueError('invalid tuning schema')
        output = bytearray()
        packed = bits = 0

        def flush():
            nonlocal packed, bits
            if bits:
                output.extend(packed.to_bytes((bits+7)//8, 'little'))
            packed = bits = 0

        for field in node['fields']:
            offset, size = field['offset'], field['size']
            width, shift = field.get('width', 0), field.get('shift', 0)
            dimensions = field.get('dimensions', [])
            if any(type(v) is not int or v < 0 for v in (offset, size, width, shift)):
                raise ValueError('invalid tuning field bounds')
            if not 1 <= size <= MAX_BYTES or not isinstance(dimensions, list) or len(dimensions) > 4:
                raise ValueError('invalid tuning field dimensions')
            if shift or (width and width != size*8):
                if dimensions or field.get('child') is not None or not 1 <= size <= 8 or not 1 <= width <= size*8 or shift+width > size*8:
                    raise ValueError('unsupported tuning bit field')
                start = origin+offset
                if start+size > len(snapshot):
                    raise ValueError('tuning field outside snapshot')
                value = int.from_bytes(snapshot[start:start+size], 'little') >> shift
                packed |= (value & ((1 << width)-1)) << bits
                bits += width
                continue
            flush()

            def element(at, dimension):
                if dimension < len(dimensions):
                    count, stride = dimensions[dimension]
                    if type(count) is not int or type(stride) is not int or not 1 <= count <= 10000 or not 1 <= stride <= MAX_BYTES:
                        raise ValueError('invalid tuning array')
                    for index in range(count):
                        element(at+index*stride, dimension+1)
                elif field.get('child') is not None:
                    output.extend(encode(field['child'], at, depth+1))
                else:
                    if size > 16 or at+size > len(snapshot):
                        raise ValueError('tuning leaf outside snapshot')
                    output.extend(snapshot[at:at+size])
                if len(output) > MAX_BYTES:
                    raise ValueError('encoded tuning exceeds bound')

            element(origin+offset, 0)
        flush()
        return output

    payload = encode(schema, 0, 0)
    return struct.pack('<IIQIIII', 0x08E06481, 0, 0, 0, 0, 0, 0) + payload


def full_attribute_allowance_packet(schema, baseline):
    """Preserve builder capacity; unlock the initial career allowance only."""
    if not isinstance(baseline, bytes) or len(baseline) != 0xB518:
        raise ValueError('complete supported progression baseline required')
    if not isinstance(schema, dict) or not isinstance(schema.get('fields'), list):
        raise ValueError('reviewed progression schema required')
    attributes = [field for field in schema['fields'] if field.get('offset') == 8 and field.get('child') is not None]
    if len(attributes) != 1:
        raise ValueError('attribute tuning root missing or duplicated')
    fields = attributes[0]['child']['fields']
    output = bytearray(baseline)
    for identifier, offset in ((MAX_PERCENT, 0x41B4), (INITIAL_PERCENT, 0x41DC)):
        matches = [field for field in fields if field.get('id') == identifier]
        if len(matches) != 1:
            raise ValueError('allowance tuning field missing or duplicated')
        field = matches[0]
        if (field['offset'] != offset or field['size'] != 4 or
                field.get('dimensions') != [[10, 4]] or field.get('child') is not None or
                field.get('width', 0) != 32 or field.get('shift', 0) != 0):
            raise ValueError('unsupported allowance tuning layout')
        current = struct.unpack_from('<10f', baseline, 8+offset)
        if any(not math.isfinite(value) or not 0 <= value <= 1 for value in current):
            raise ValueError('invalid baseline allowance')
        # MAX_PERCENT also determines the builder allocation pool. Raising it
        # changes build construction and can leave unspendable points at caps.
        # Initial allowance 1.0 releases the full native pool without changing it.
        if identifier == INITIAL_PERCENT:
            struct.pack_into('<10f', output, 8+offset, *([1.0]*10))
    return encode_fixed_tuning(schema, bytes(output))
