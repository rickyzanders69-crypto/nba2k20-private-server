"""Guarded non-executable loaded-profile adapter for the supported research host.

The durable grant lives on the server. Reapply after each native profile load;
never rewrite an unverified save format or executable code.
"""
import struct
from server.mycareer.park_rank import LEGEND, rank_unlocks

GETTER = bytes.fromhex('488b0579ca97044885c07411488b4018')
UNLOCK_GETTER = bytes.fromhex('488b05916689044863d10fb68402c8240100c3')


def apply_rank_unlocks(read, write, base, rank):
    """Synchronize only native rank-derived rewards, never unrelated unlocks."""
    if read(base + 0x1152900, len(UNLOCK_GETTER)) != UNLOCK_GETTER:
        raise ValueError('unsupported unlock getter')
    requirements = [struct.unpack('<I', read(base + 0x6644DF4 + i * 16, 4))[0]
                    for i in range(70)]
    desired = rank_unlocks(rank, requirements)
    pointer_address = base + 0x59E8F98
    target = struct.unpack('<Q', read(pointer_address, 8))[0]
    if not target:return False
    current = read(target + 0x124C8, 70)
    if len(current) != 70 or any(value > 1 for value in current):
        raise ValueError('invalid loaded unlock flags')
    if struct.unpack('<Q', read(pointer_address, 8))[0] != target:return False
    changed = False
    for index, value in desired.items():
        if current[index] == value:continue
        if struct.unpack('<Q', read(pointer_address, 8))[0] != target:return changed
        address = target + 0x124C8 + index
        write(address, bytes([value]))
        if read(address, 1) != bytes([value]):
            raise ValueError('unlock grant verification failed')
        changed = True
    return changed


def apply_rank_grant(read, write, base, rank):
    if type(rank) is not int or rank != LEGEND:
        raise ValueError('unsupported rank grant')
    if read(base + 0x105E820, len(GETTER)) != GETTER:
        raise ValueError('unsupported rank getter')
    if struct.unpack('<I', read(base + 0x28BF2F8, 4))[0] != 0x36927420:
        raise ValueError('unsupported rank enumeration')
    def profile():
        root = struct.unpack('<Q', read(base + 0x59DB2A0, 8))[0]
        if not root:return 0
        player = struct.unpack('<Q', read(root + 0x18, 8))[0]
        if not player:return 0
        return struct.unpack('<Q', read(player + 0xD8, 8))[0]
    target = profile()
    if not target:return False
    before = read(target + 0x1A3, 1)
    if len(before) != 1 or before[0] > LEGEND:
        raise ValueError('unexpected loaded rank')
    if before[0] == rank:return False
    if profile() != target: return False
    write(target + 0x1A3, bytes([rank]))
    if read(target + 0x1A3, 1) != bytes([rank]):
        raise ValueError('rank grant verification failed')
    return True
