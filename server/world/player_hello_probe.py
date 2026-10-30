"""Bounded loopback transport probe through authenticated player HELLO.

Admission is implemented; world initialization is not. The probe deliberately
sends no application ACK, object data or gameplay success. It retains at most
one private player snapshot in memory, never in logs or on disk.
"""
import hashlib
import socketserver
import time

from server.world.player_hello import decode_player_hello_seed
from server.world.relay_admission import RelayAdmission, admit_connect, _unsigned
from server.world.relay_packet import decode_relay_packet


class _Handler(socketserver.BaseRequestHandler):
    def handle(self):
        data, connection=self.request
        reply=self.server.process_datagram(data,self.client_address)
        if reply is not None:
            connection.sendto(reply,self.client_address)


class PlayerHelloProbeServer(socketserver.UDPServer):
    max_packet_size=2048  # one extra byte catches native-width overflow

    def __init__(self,admission: RelayAdmission,*,user_id: int,machine_id: int,
                 port=0,lifetime_seconds=60,clock=time.monotonic):
        if not isinstance(admission,RelayAdmission):
            raise ValueError('local relay admission required')
        for identity in (user_id,machine_id):
            _unsigned(identity,64)
            if not identity:
                raise ValueError('authenticated identities required')
        if type(port) is not int or not 0<=port<=65535:
            raise ValueError('invalid local UDP port')
        if type(lifetime_seconds) is not int or not 1<=lifetime_seconds<=3600:
            raise ValueError('probe lifetime must be bounded')
        self.admission=admission
        self.user_id=user_id
        self.machine_id=machine_id
        self._clock=clock
        self._deadline=clock()+lifetime_seconds
        self._peer=None
        self._seed=None
        self._digest=None
        self._accepted=0
        self._rejected=0
        self._duplicates=0
        super().__init__(('127.0.0.1',port),_Handler)

    def process_datagram(self,data,peer):
        if self._clock()>=self._deadline:
            self.clear_private_state()
            return None
        reply=admit_connect(data,self.admission)
        if reply is not None:
            self._peer=peer
            return reply
        if peer!=self._peer:
            self._rejected+=1
            return None
        try:
            packet=decode_relay_packet(data)
            if (packet.channel!=self.admission.channel
                    or packet.session_word!=self.admission.session_word
                    or packet.flags not in (2,3)):
                raise ValueError('unexpected client relay identity or flags')
            seed=decode_player_hello_seed(packet.payload,self.user_id)
            if seed.hello.sender_machine_id!=self.machine_id:
                raise ValueError('unexpected authenticated machine')
            digest=hashlib.sha256(packet.payload).digest()
            if self._seed is not None:
                if digest!=self._digest:
                    raise ValueError('probe already holds a different snapshot')
                self._duplicates+=1
                return None
            self._seed=seed
            self._digest=digest
            self._accepted+=1
        except (ValueError,TypeError):
            self._rejected+=1
        return None

    def metadata(self):
        expired=self._clock()>=self._deadline
        if expired:
            self.clear_private_state()
        return {'implemented_world':False,'expired':expired,
                'admitted':self._peer is not None,
                'player_snapshot_received':self._seed is not None,
                'accepted_snapshots':self._accepted,
                'rejected_packets':self._rejected,
                'duplicate_snapshots':self._duplicates}

    def clear_private_state(self):
        self._seed=None
        self._digest=None
        self._peer=None

    def service_actions(self):
        if self._clock()>=self._deadline:
            self.clear_private_state()

    def server_close(self):
        self.clear_private_state()
        super().server_close()
