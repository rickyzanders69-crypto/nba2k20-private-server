"""Encode reviewed native badge-budget fields; not a grant or save adapter.

The caller must verify build-specific budgets and take a current snapshot of
spent points and progress before applying this response. Stale spent-point
snapshots would reset badge allocation accounting. No live route enables this.
"""
import binascii

from tools.scripts.profile_sync_fixture import qword

CATEGORIES = ('FINISHING', 'SHOOTING', 'PLAYMAKING', 'DEFENSE')
CATEGORY = 0x751229B2
PROGRESS = 0x35668754
EARNED = 0xA047433D
SPENT = 0x2F57AF06
IDENTIFIER = 0x1423ADD2


def full_budget_records(*, budgets, earned, spent, progress):
    """Replace earned totals with legal maxima, retaining current accounting.

    These are total earned points, not additional points. Individual equipped
    badge levels are deliberately absent. The native collector reads one entry
    of each field per category and applies SPENT alongside EARNED.
    """
    import struct

    snapshots = (budgets, earned, spent, progress)
    if any(not isinstance(values, dict) or set(values) != set(CATEGORIES)
           for values in snapshots):
        raise ValueError('exactly four verified badge categories required')
    records = []
    for category in CATEGORIES:
        cap, current, allocated, partial = (values[category] for values in snapshots)
        if any(type(value) is not int for value in (cap, current, allocated, partial)):
            raise ValueError('integer badge accounting required')
        if not 0 <= allocated <= current <= cap <= 100:
            raise ValueError('badge accounting exceeds verified potential')
        if not 0 <= partial <= 0x7FFFFFFF:
            raise ValueError('badge progress outside supported range')
        records.extend((struct.pack('>IIII', CATEGORY, IDENTIFIER,
                                    binascii.crc32(category.encode('ascii')), 0),
                        qword(PROGRESS, partial), qword(EARNED, cap),
                        qword(SPENT, allocated)))
    return b''.join(records)
