"""Offline unsigned bit primitives, informed by 1D52350; not a profile codec.

Bit order must be supplied explicitly: the profile's active mode is unverified.
No game access, file loading, signed conversion, transforms or save generation.
"""
MAX_BYTES = 1024 * 1024


def _order(order):
    if order not in ("msb", "lsb"):
        raise ValueError("bit order must be msb or lsb")


def _width(width):
    if type(width) is not int or not 1 <= width <= 64:
        raise ValueError("width must be an integer from 1 through 64")


def pack_unsigned(fields, *, bit_order):
    """Pack (value, width) pairs; pad unused bits of the last byte with zero."""
    _order(bit_order)
    output = bytearray()
    position = 0
    for value, width in fields:
        _width(width)
        if type(value) is not int or not 0 <= value < 1 << width:
            raise ValueError("unsigned value does not fit width")
        if position + width > MAX_BYTES * 8:
            raise ValueError("bit stream exceeds inspection bound")
        for index in range(width):
            byte, bit = divmod(position, 8)
            if byte == len(output):
                output.append(0)
            source = width - 1 - index if bit_order == "msb" else index
            target = 7 - bit if bit_order == "msb" else bit
            output[byte] |= ((value >> source) & 1) << target
            position += 1
    return bytes(output)


def unpack_unsigned(data, widths, *, bit_order):
    """Decode exactly the requested widths; do not infer trailing field layout."""
    _order(bit_order)
    if not isinstance(data, bytes) or len(data) > MAX_BYTES:
        raise ValueError("bounded bytes input required")
    position = 0
    result = []
    for width in widths:
        _width(width)
        if position + width > len(data) * 8:
            raise ValueError("truncated bit stream")
        value = 0
        for index in range(width):
            byte, bit = divmod(position, 8)
            source = 7 - bit if bit_order == "msb" else bit
            target = width - 1 - index if bit_order == "msb" else index
            value |= ((data[byte] >> source) & 1) << target
            position += 1
        result.append(value)
    return result
