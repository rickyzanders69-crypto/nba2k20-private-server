"""Opt-in single-client userdata loopback; no grants or durable profile writes.

Native USERDATA sending: 107A1C3 (raw extent), 1070440/1070516
(compressed field and envelope). Inner userdata semantics remain opaque.
"""
import struct
import zlib
from tools.scripts.response_fixture import inspect_response_fixture
from server.world.relay_admission import _unsigned

USERDATA_PACKET=0xED71349E
USERDATA=0xCDBD175E
RAW_BYTES=0x461C8


def userdata_loopback(message, *, machine_id, server_machine_id):
    """Validate a registered stream's own update and return it only to itself.

    The caller must enforce fresh player/match registration. This does not
    authorize broadcasting userdata to other players or writing profile state.
    """
    _unsigned(machine_id,64);_unsigned(server_machine_id,64)
    if type(message) is not bytes or not 76<=len(message)<=32768:
        raise ValueError('userdata bounds')
    total,kind,sender=struct.unpack_from('<IIQ',message)
    context,size=struct.unpack_from('>QI',message,16)
    if total!=len(message) or kind!=USERDATA_PACKET or sender!=machine_id or context or size!=len(message)-28:
        raise ValueError('userdata envelope')
    body=message[28:]
    report=inspect_response_fixture(body)
    fields={r['field_id']:r for r in report['records']}
    if len(report['records'])!=2 or set(fields)!={'970e50df','b18f14ce'}:
        raise ValueError('userdata fields')
    subtype,blob=fields['b18f14ce'],fields['970e50df']
    if subtype['kind']!='identifier-dword' or struct.unpack_from('>I',body,subtype['offset']+8)[0]!=USERDATA:
        raise ValueError('userdata subtype')
    if blob['kind']!='bytes' or not 1<=blob['payload_bytes']<=32768:
        raise ValueError('userdata compressed bound')
    at=blob['payload_offset'];end=at+blob['payload_bytes']
    if at!=report['payload_base'] or not end<=len(body)<=end+7:
        raise ValueError('userdata payload layout')
    decoder=zlib.decompressobj()
    try:raw=decoder.decompress(body[at:end],RAW_BYTES+1)
    except zlib.error as error:raise ValueError('userdata compression') from error
    if len(raw)!=RAW_BYTES or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
        raise ValueError('userdata expanded bound')
    # Preserve the validated payload byte-for-byte; only replace transport sender.
    return struct.pack('<IIQ',total,kind,server_machine_id)+message[16:]
