"""Local match-data synchronization over Comms, preceding world HELLO.

Native SyncMatchDataWithServerWebSocket wraps a raw VC fieldlist in the same
16-byte envelope with type B4C5329D. Its receive path processes the reply with
the existing match-result validator. This is not a world-object ACK.
"""
import struct
from server.world.hello import ENVELOPE
from server.world.relay_admission import _unsigned
from tools.scripts.response_fixture import inspect_response_fixture, _unwrap

MATCH_SYNC = 0xB4C5329D


def match_sync_reply(message, *, match_id, user_id, response_body, allow_initial=False,
                     registered_context=None):
    for value in (match_id,user_id):
        _unsigned(value,64)
        if not value:raise ValueError('authenticated match identities required')
    if not 32<=len(message)<=32768:
        raise ValueError('match sync outside diagnostic bound')
    total,kind,context=ENVELOPE.unpack_from(message)
    # Unlike a player HELLO, this header word comes from Match+68. Its
    # identity semantics remain unverified. Do not treat it as an account or
    # authenticate with it. Bind the unguessable local route to the trusted
    # login user and validate that user's assigned match in the body instead.
    if total!=len(message) or kind!=MATCH_SYNC:
        raise ValueError('unexpected match sync envelope')
    payload=message[ENVELOPE.size:]
    body,_=_unwrap(payload)
    records=inspect_response_fixture(payload)['records']
    def number(field):
        found=[r for r in records if r['field_id']==field]
        if len(found)!=1 or found[0]['kind']!='unsigned-qword':
            raise ValueError('match sync identity mismatch:'+field)
        return struct.unpack_from('>Q',body,found[0]['offset']+8)[0]
    requested=number('d4c0767a')
    initial=(allow_initial and requested==0 and context==0 and number('1780ec1f')==0)
    if requested!=match_id and not initial:raise ValueError('match sync identity mismatch:d4c0767a')
    users=[r for r in records if r['field_id']=='3a60fe52']
    # Native incremental sync omits unchanged users. Only a previously
    # authenticated session may omit this field, with both assigned IDs intact.
    if not users and registered_context is not None:
        _unsigned(registered_context,64)
        if not registered_context or context!=registered_context or requested!=match_id:
            raise ValueError('match sync registered context mismatch')
    elif number('3a60fe52')!=user_id:
        raise ValueError('match sync identity mismatch:3a60fe52')
    raw,_=_unwrap(response_body)
    response_records=inspect_response_fixture(raw)['records']
    # Native validation skips assigned ID/version/state fields if a Comms URI
    # is present. Only the initial HTTP routing reply may carry that URI.
    if any(r['field_id']=='62d10724' for r in response_records):
        raise ValueError('match sync reply must omit Comms routing field')
    if len(raw)>32768-ENVELOPE.size:raise ValueError('match sync reply too large')
    # The match handler consumes the fieldlist; sender zero denotes this
    # local directory service, not a fabricated remote player's identity.
    return ENVELOPE.pack(ENVELOPE.size+len(raw),MATCH_SYNC,0)+raw


class MatchSyncSession:
    """Retain authentication across incremental updates on one private route."""
    def __init__(self, *, match_id, user_id, machine_id, response_body):
        _unsigned(machine_id,64)
        if not machine_id:raise ValueError('nonzero assigned machine required')
        self.options=dict(match_id=match_id,user_id=user_id,response_body=response_body)
        self.machine_id=machine_id
        self.registered=False

    def __call__(self,message):
        reply=match_sync_reply(message,allow_initial=True,
            registered_context=self.machine_id if self.registered else None,**self.options)
        self.registered=True
        return reply
