"""Strict decoder for the Buy Boost cart on the shared 853DA8F7 service.

Decoding does not authorize or debit a purchase. A caller must bind the career
and provide retry-safe purchase identity before committing consumable stock.
"""
from dataclasses import dataclass
import gzip
from hashlib import sha256
import struct
from server.stores.consumable_prices import field
from server.stores.consumables import ConsumableInventory
from tools.scripts.profile_sync_fixture import qword, result_records
from tools.scripts.response_fixture import _unwrap

QWORD = 0x3D9E5089
IDENTIFIER = 0x1423ADD2
ITEM = 0xFD76CFBD
ITEM_TYPE = 0xC1ED2239
SAVE = 0xD5E5F21D
CAREER = 0x94C3C196
BOOST = 0xBB8189C6

@dataclass(frozen=True)
class BoostCart:
    career_id: int
    items: tuple


def is_boost_checkout(request):
    if len(request) > 4096:
        return False
    raw, _ = _unwrap(request)
    return any(
        struct.unpack_from('>III', raw, offset) == (ITEM_TYPE, IDENTIFIER, BOOST)
        for offset in range(0, min(len(raw), 4096) - 15, 16)
    )


def parse_boost_cart(request, prices):
    if len(request) > 4096:
        raise ValueError('boost cart exceeds bound')
    raw, _ = _unwrap(request)
    if not 16 <= len(raw) <= 4096 or len(raw) % 16 or raw[-16:] != bytes(16):
        raise ValueError('invalid boost cart framing')
    groups = {}
    for offset in range(0, len(raw)-16, 16):
        key, kind = struct.unpack_from('>II', raw, offset)
        if kind not in (QWORD, IDENTIFIER):
            raise ValueError('invalid boost cart type')
        value = struct.unpack_from('>Q' if kind == QWORD else '>I', raw, offset+8)[0]
        groups.setdefault(key, []).append((kind, value))
    count = len(groups.get(ITEM, []))
    if not 1 <= count <= 12:
        raise ValueError('invalid boost cart size')
    schema = {ITEM:(IDENTIFIER,count), ITEM_TYPE:(IDENTIFIER,count),
              SAVE:(QWORD,count), CAREER:(QWORD,1)}
    for index in range(count):
        schema[field(f'ITEM{index}_COUNT')] = (QWORD,1)
        schema[field(f'ITEM{index}_EXPECTED_PRICE')] = (QWORD,1)
    if set(groups) != set(schema):
        raise ValueError('unexpected boost cart fields')
    if any(len(groups[key]) != number or any(kind != expected for kind,_ in groups[key])
           for key,(expected,number) in schema.items()):
        raise ValueError('invalid boost cart multiplicity')
    career = groups[CAREER][0][1]
    if not career or any(value != career for _,value in groups[SAVE]):
        raise ValueError('mixed or missing boost career')
    items = []
    for index,(_,identity) in enumerate(groups[ITEM]):
        packs = groups[field(f'ITEM{index}_COUNT')][0][1]
        price = groups[field(f'ITEM{index}_EXPECTED_PRICE')][0][1]
        if groups[ITEM_TYPE][index][1] != BOOST or identity not in prices:
            raise ValueError('unsupported boost item')
        if not 1 <= packs <= 100 or price != prices[identity]:
            raise ValueError('invalid boost quantity or price')
        items.append((identity,packs))
    if len({identity for identity,_ in items}) != count:
        raise ValueError('duplicate boost cart item')
    return BoostCart(career, tuple(items))


class NativeBoostCheckout:
    """Commit a decoded cart after the transport authenticates its operation."""

    skill_slots = (
        0x4822E8A5, 0x6C0E5921, 0x8577FD4E, 0x3E1552FE,
        0x456A08BA, 0x12317592, 0xB4C321D5,
    )
    energy_slots = (0xED175BE5, 0x4C99DC6D, 0xF713373A)
    products_by_slot = (
        (0x667C0CFF, 0xD9BF4CA0),
        (0x597CAAF3, 0xD036002D),
        (0xDC0987FA, 0xA96FCDA4),
        (0x7EA52C59, 0xE612935D),
        (0x0B2CED51, 0xE8BC92AE),
        (0x76EF3D6A, 0x59CAB85A),
    )

    def __init__(self, ledger, *, prices):
        product_ids = {item for pair in self.products_by_slot for item in pair}
        if set(prices) != product_ids:
            raise ValueError('prices must cover the outdoor boost catalog')
        products = {}
        for slot_id, pair in zip(self.skill_slots, self.products_by_slot):
            for item_id, units in zip(pair, (1, 10)):
                products[item_id] = (self._slot_key(slot_id), units, prices[item_id])
        self.inventory = ConsumableInventory(ledger, products, maximum=99)
        self.prices = dict(prices)

    @staticmethod
    def _slot_key(slot_id):
        return f'boost-{slot_id:08x}'

    def purchase(self, request, *, account, career_id, operation):
        cart = parse_boost_cart(request, self.prices)
        if type(career_id) is not int or cart.career_id != career_id:
            raise ValueError('boost career does not match authenticated career')
        operation = self.inventory.ledger._identifier(operation)
        return self.inventory.purchase_cart(
            account=account, operation=f'boost:{career_id}:{operation}', items=cart.items,
        )

    def purchase_request(self, request, *, account, career_id, request_ids):
        """Deduplicate delivery of a checkout using its transport request ID."""
        if len(request_ids) != 1:
            raise ValueError('expected one boost request ID')
        request_id = request_ids[0]
        if (not isinstance(request_id, str) or not 1 <= len(request_id) <= 128
                or any(not 33 <= ord(character) <= 126 for character in request_id)):
            raise ValueError('invalid boost request ID')
        operation = sha256(request_id.encode('ascii')).hexdigest()
        return self.purchase(request, account=account, career_id=career_id, operation=operation)

    def response(self, request, *, registration, request_ids):
        cart = parse_boost_cart(request, self.prices)
        registration._registered_build(cart.career_id)
        result = self.purchase_request(
            request, account=registration.owner, career_id=cart.career_id,
            request_ids=request_ids,
        )
        return gzip.compress(
            result_records() + qword(0x93B1E1E4, result['balance_vc']) + bytes(16), mtime=0,
        )

    def stock_records(self, *, account):
        """Return the ten stock records read by the PC client."""
        quantities = self.inventory.quantities(account=account)
        records = bytearray()
        for slot_id in (*self.skill_slots, *self.energy_slots):
            quantity = quantities.get(self._slot_key(slot_id), 0)
            if not 0 <= quantity <= self.inventory.maximum:
                raise ValueError('saved boost quantity exceeds native limit')
            records += struct.pack('>IIII', 0xFEC00E03, IDENTIFIER, slot_id, 0)
            records += struct.pack('>IIQ', 0xE08B01F9, QWORD, quantity)
        return bytes(records)
