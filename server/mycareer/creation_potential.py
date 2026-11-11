"""Native creation response additions from an independently verified contract.

The resolver is internal, never the client cart or its requested point counts.
It must validate the complete immutable build and derive its legal badge caps.
This adapter is deliberately confined to a new registration operation.
"""
import struct

from server.mycareer.badge_potential import CATEGORIES, full_budget_records
from server.mycareer.progression_tuning import full_attribute_allowance_packet


class CreationPotential:
    def __init__(self, *, schema, baseline, resolve_badge_budgets, activate=None):
        if not callable(resolve_badge_budgets):
            raise ValueError('verified build resolver required')
        self.packet = full_attribute_allowance_packet(schema, baseline)
        self.resolve_badge_budgets = resolve_badge_budgets
        self.activate = activate

    def records(self, build):
        budgets = self.resolve_badge_budgets(build)
        zero = dict.fromkeys(CATEGORIES, 0)
        badges = full_budget_records(budgets=budgets, earned=zero,
                                     spent=zero, progress=zero)
        # Native byte-vector framing includes one reserved sixteen-byte slot.
        tuning = (struct.pack('>IIII', 0xC7DBA89B, 0x36182E83, 0, len(self.packet))
                  + bytes(16) + self.packet)
        return badges + tuning

    def refresh_tuning(self, records):
        """Upgrade only cached tuning; retain the original creation badge grant."""
        marker=struct.pack('>II',0xC7DBA89B,0x36182E83)
        offsets=[i for i in range(0,len(records)-31,16) if records[i:i+8]==marker]
        if len(offsets)!=1:raise ValueError('cached creation tuning missing or duplicated')
        offset=offsets[0]
        reserved,length=struct.unpack_from('>II',records,offset+8)
        if reserved or records[offset+16:offset+32]!=bytes(16) or offset+32+length!=len(records):
            raise ValueError('invalid cached creation tuning')
        return records[:offset]+struct.pack('>IIII',0xC7DBA89B,0x36182E83,0,len(self.packet))+bytes(16)+self.packet
