"""Bounded unpacking of nested player data; inner schemas remain unverified.

Returned bytes contain private player data. Do not log or automatically repr
them. Successful decompression is not successful appearance initialization.
"""
import zlib

from server.world.player_archive import MAX_ARCHIVE_BYTES

# Native destination capacities before the corresponding nested reader runs.
NESTED_CAPACITIES = {
    94: 0x60,
    95: 0xf50,
    96: 0x280,
    97: 0x1f68,
    98: 0x2a0,
    **{index:0x230 for index in range(106,137)},
    139: 0x70,
}


def decompress_nested_player_field(index: int, data: bytes) -> bytes | None:
    """Unpack one zlib stream, or preserve native zero-length 'no data'.

    The native caller passes windowBits=0 to inflateInit2 and a fixed output
    capacity. Python's zlib wrapper accepts the same ordinary zlib format; this
    implementation deliberately rejects trailing streams/data and oversize
    expansion before allocating an unbounded output.
    """
    if type(index) is not int or index not in NESTED_CAPACITIES:
        raise ValueError('not a supported nested player field')
    if type(data) is not bytes or len(data)>MAX_ARCHIVE_BYTES:
        raise ValueError('nested player input outside supported size')
    if not data:
        return None
    capacity=NESTED_CAPACITIES[index]
    decoder=zlib.decompressobj(zlib.MAX_WBITS)
    try:
        output=decoder.decompress(data,capacity+1)
    except zlib.error:
        raise ValueError('invalid nested player zlib stream') from None
    if len(output)>capacity or decoder.unconsumed_tail:
        raise ValueError('nested player data exceeds native destination capacity')
    if not decoder.eof:
        raise ValueError('truncated nested player zlib stream')
    if decoder.unused_data:
        raise ValueError('trailing nested player data or streams')
    return output
