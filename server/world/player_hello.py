"""Read the client-supplied player snapshot inside a native HELLO request.

Successful structural validation is not world admission or a spawn: decoded
nested schemas and authoritative initialization remain separate requirements.
"""
import struct
from dataclasses import dataclass

from server.world.hello import WorldHello, decode_world_hello
from server.world.object_packet import PLAYER_OBJECT
from server.world.schema import PLAYER_SCHEMA_FINGERPRINT
from server.world.player_archive import PlayerArchive, decode_player_archive, NESTED_ARCHIVE_INDICES
from server.world.player_nested import decompress_nested_player_field
from server.world.relay_admission import _unsigned
from tools.scripts.response_fixture import inspect_response_fixture, _unwrap

PLAYER_SNAPSHOT_FIELD = '9b661ed7'
HELLO_METADATA_FIELD = '214b1e0a'


@dataclass(frozen=True, repr=False)
class PlayerHelloSeed:
    hello: WorldHello
    player: PlayerArchive
    connection_metadata: bytes
    decoded_nested: tuple[tuple[int, bytes], ...]

    def metadata(self):
        return {'kind':'player-hello-seed',
                'present_player_fields':self.player.metadata()['present_fields'],
                'decoded_nested_fields':len(self.decoded_nested),
                'connection_metadata_bytes':len(self.connection_metadata)}


def decode_player_hello_seed(message: bytes, expected_user_id: int) -> PlayerHelloSeed:
    """Require matching authenticated user and consistent inner/outer ID.

    The expected user must come from the local authenticated session, never
    from an untrusted request field. No state, acknowledgment or VC changes.
    """
    _unsigned(expected_user_id,64)
    if not expected_user_id:
        raise ValueError('authenticated local user identity required')
    hello=decode_world_hello(message)
    if hello.object_type!=PLAYER_OBJECT:
        raise ValueError('HELLO does not contain a player object')
    if hello.schema_fingerprint != PLAYER_SCHEMA_FINGERPRINT:
        raise ValueError('unsupported player schema fingerprint')
    report=inspect_response_fixture(hello.payload)
    if len(report['records'])!=2:
        raise ValueError('unsupported player HELLO container fields')
    records={}
    body,_=_unwrap(hello.payload)
    for record in report['records']:
        identifier=record['field_id']
        if (identifier not in (PLAYER_SNAPSHOT_FIELD,HELLO_METADATA_FIELD)
                or identifier in records or record['kind']!='bytes'):
            raise ValueError('invalid player HELLO container')
        start=record['payload_offset'];size=record['payload_bytes']
        records[identifier]=bytes(body[start:start+size])
    player=decode_player_archive(records[PLAYER_SNAPSHOT_FIELD],zero_padded_capacity=2048)
    if player.object_id!=hello.object_id:
        raise ValueError('player object identity mismatch')
    user_field=player.fields[0]
    if user_field is None or struct.unpack('<Q',user_field)[0]!=expected_user_id:
        raise ValueError('player snapshot does not belong to authenticated user')
    nested=[]
    for index in sorted(NESTED_ARCHIVE_INDICES):
        value=player.fields[index]
        if value:
            decoded=decompress_nested_player_field(index,value)
            if decoded is not None:
                nested.append((index,decoded))
    return PlayerHelloSeed(hello,player,records[HELLO_METADATA_FIELD],tuple(nested))
