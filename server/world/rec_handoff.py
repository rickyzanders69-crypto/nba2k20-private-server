"""Verified native Rec connection header; not a host allocator or world spawn.

Only use after allocating a real compatible local Comms endpoint. This codec
alone does not assign a running match, initialize a room or start gameplay.
"""
import struct
from urllib.parse import urlsplit
from server.world.hello import ENVELOPE
from server.world.rec_lobby import PROAM_WALKON
from server.world.relay_admission import _unsigned

CHANGE_SERVER=0xD0DAFC9F
CONNECT_SUBTYPE=0xB0BF29B0


def encode_rec_handoff(*,match_id,endpoint,matchmaking_type,platform,region='',sender_machine_id=0):
    for value,width in ((match_id,64),(matchmaking_type,32),(platform,32),(sender_machine_id,64)):
        _unsigned(value,width)
    if not match_id:raise ValueError('allocated Rec match required')
    if type(endpoint) is not str or type(region) is not str:
        raise ValueError('text connection parameters required')
    try:
        uri=endpoint.encode('ascii');label=region.encode('utf-8');parsed=urlsplit(endpoint)
        port=parsed.port
    except (UnicodeError,ValueError):raise ValueError('invalid local Rec endpoint') from None
    if (parsed.scheme!='ws' or parsed.hostname!='127.0.0.1' or not port or
            parsed.username is not None or parsed.password is not None or
            parsed.query or parsed.fragment or not parsed.path.startswith('/comms/') or
            b'\0' in uri or b'\0' in label or len(uri)>1023 or len(label)>127):
        raise ValueError('bounded loopback Rec endpoint required')
    body=bytearray(0xea+len(uri)+1)
    struct.pack_into('>I',body,0,CONNECT_SUBTYPE)
    struct.pack_into('>Q',body,4,match_id)
    for offset,value in ((0x1c,PROAM_WALKON),(0x24,PROAM_WALKON),
                         (0xb8,matchmaking_type),(0x28,platform)):
        struct.pack_into('>I',body,offset,value)
    body[0x2c:0x2c+len(label)]=label
    # +E8 is the optional metadata size. Zero means no appended metadata;
    # the NUL-terminated Comms URI starts at +EA in both cases.
    body[0xea:0xea+len(uri)]=uri
    return ENVELOPE.pack(16+len(body),CHANGE_SERVER,sender_machine_id)+body
