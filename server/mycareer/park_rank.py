"""Explicit operator grants, scoped to the server's authenticated owner context.

The research host supplies a single local owner; this is not public authentication.
"""
import json
from pathlib import Path

LEGEND = 16


def rank_unlocks(rank, packed_requirements):
    """Evaluate the native rank grant/revoke thresholds; leave other rewards alone."""
    if type(rank) is not int or not 0 <= rank <= LEGEND:
        raise ValueError('invalid rank')
    if len(packed_requirements) != 70:
        raise ValueError('invalid unlock requirement count')
    result = {}
    for index, packed in enumerate(packed_requirements):
        if type(packed) is not int or not 0 <= packed <= 0xffffffff:
            raise ValueError('invalid unlock requirement')
        grant = (packed >> 1) & 31
        revoke = (packed >> 7) & 31
        if (packed & 1 and grant > LEGEND) or (packed & 64 and revoke > LEGEND):
            raise ValueError('invalid rank threshold')
        if packed & 1:
            result[index] = int(rank >= grant and not (packed & 64 and rank >= revoke))
    return result


def load_rank_grant(path, owner):
    data = Path(path).read_bytes()
    if len(data) > 4096:
        raise ValueError('rank policy exceeds bound')
    policy = json.loads(data)
    if set(policy) != {'version', 'owner', 'rank'} or type(policy['version']) is not int or policy['version'] != 1:
        raise ValueError('invalid rank policy')
    if not isinstance(policy['owner'], str) or policy['owner'] != owner:
        raise ValueError('rank policy owner mismatch')
    if type(policy['rank']) is not int or policy['rank'] != LEGEND:
        raise ValueError('unsupported rank grant')
    return policy['rank']
