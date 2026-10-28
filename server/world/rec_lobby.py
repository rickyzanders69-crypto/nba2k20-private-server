"""Authenticated Rec entry and bounded waiting lobbies; no game host yet."""
from dataclasses import dataclass
import secrets
import struct
import threading
import time
from server.world.hello import ENVELOPE
from server.world.relay_admission import _unsigned
from tools.scripts.response_fixture import inspect_response_fixture, _unwrap

COMMAND_PACKET=0xB18F14CE
PROAM_WALKON=0x99B10EC2
COMMAND_PREFIX=struct.Struct('>QQI')


def decode_rec_entry(message, machine_id):
    """Return a correlation ID, never accept a request-provided login identity."""
    _unsigned(machine_id,64)
    if not machine_id or not 52<=len(message)<=32768:
        raise ValueError('invalid Rec entry bounds')
    total,kind,sender=ENVELOPE.unpack_from(message)
    if total!=len(message) or kind!=COMMAND_PACKET or sender!=machine_id:
        raise ValueError('Rec entry framing or owner mismatch')
    request,context,size=COMMAND_PREFIX.unpack_from(message,16)
    if not request or context or size!=len(message)-36:
        raise ValueError('unsupported Rec entry context or length')
    payload=message[36:]
    body,_=_unwrap(payload)
    if len(body)>32768:raise ValueError('Rec entry fieldlist too large')
    records=inspect_response_fixture(payload)['records']
    if len(records)>64:raise ValueError('too many Rec entry fields')
    for field,expected in (('b18f14ce',0x5BB78C48),('68b693b2',PROAM_WALKON)):
        found=[r for r in records if r['field_id']==field]
        if (len(found)!=1 or found[0]['kind']!='identifier-dword' or
                struct.unpack_from('>I',body,found[0]['offset']+8)[0]!=expected):
            raise ValueError('unsupported Rec command')
    return request


@dataclass(frozen=True,repr=False)
class RecTicket:
    lobby_id: int
    slot: int
    state: str

    @property
    def team(self):return self.slot//5


class RecLobbyService:
    """FIFO lobbies with unique reservations, balanced teams and expiring leases.

    Caller identity comes from the authenticated session. A full roster is only
    ready for host allocation, never proof of a running native Rec match.
    """
    def __init__(self, *, max_lobbies=32, lease_seconds=180, clock=time.monotonic):
        if type(max_lobbies) is not int or not 1<=max_lobbies<=128:
            raise ValueError('bounded lobby count required')
        if type(lease_seconds) is not int or not 1<=lease_seconds<=900:
            raise ValueError('bounded lobby lease required')
        self.max_lobbies=max_lobbies
        self.lease_seconds=lease_seconds
        self.clock=clock
        self._lobbies={}
        self._members={}
        self._owners={}
        self._lock=threading.RLock()

    def _expire(self):
        now=self.clock()
        for user,(_,_,deadline) in tuple(self._members.items()):
            if now>=deadline:self._remove(user)

    def _remove(self,user):
        member=self._members.pop(user,None)
        if member is None:return
        self._owners.pop(user,None)
        lobby,slot,_=member
        self._lobbies[lobby][slot]=None
        if not any(self._lobbies[lobby]):del self._lobbies[lobby]

    def _ticket(self,user):
        lobby,slot,_=self._members[user]
        state='ready-for-host' if all(self._lobbies[lobby]) else 'waiting-for-players'
        return RecTicket(lobby,slot,state)

    def join(self,user_id, *, owner=None):
        _unsigned(user_id,64)
        if not user_id:raise ValueError('authenticated user required')
        with self._lock:
            self._expire()
            if user_id in self._members:
                if self._owners[user_id] is not owner:
                    raise ValueError('Rec reservation belongs to another connection')
                lobby,slot,_=self._members[user_id]
            else:
                lobby=next((key for key,slots in self._lobbies.items() if None in slots),None)
                if lobby is None:
                    if len(self._lobbies)>=self.max_lobbies:raise ValueError('Rec waiting capacity reached')
                    lobby=secrets.randbits(64)
                    while not lobby or lobby in self._lobbies:lobby=secrets.randbits(64)
                    self._lobbies[lobby]=[None]*10
                slots=self._lobbies[lobby]
                slot=next(i for i in (0,5,1,6,2,7,3,8,4,9) if slots[i] is None)
                slots[slot]=user_id
            self._members[user_id]=(lobby,slot,self.clock()+self.lease_seconds)
            self._owners[user_id]=owner
            return self._ticket(user_id)

    def leave(self,user_id, *, owner=None):
        _unsigned(user_id,64)
        with self._lock:
            if user_id in self._members and self._owners[user_id] is owner:self._remove(user_id)

    def ticket(self,user_id, *, owner=None):
        _unsigned(user_id,64)
        with self._lock:
            self._expire()
            if user_id in self._members and self._owners[user_id] is owner:return self._ticket(user_id)
            return None

    def metadata(self):
        with self._lock:
            self._expire()
            return {'lobbies':len(self._lobbies),'reserved_players':len(self._members),
                    'ready_for_host':sum(all(slots) for slots in self._lobbies.values()),
                    'game_host_implemented':False}
