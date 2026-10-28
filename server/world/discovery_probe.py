"""Single-member local discovery response for bounded transport diagnostics.

This advertises a real loopback relay listener, not a playable Neighborhood.
The caller must supply the local session's trusted user and machine identity,
keep the listener alive and stop advertising when it expires. No save/VC writes.
"""
import gzip
import struct
from dataclasses import dataclass
from server.world.relay_admission import RelayAdmission, _unsigned
from server.world.relay_endpoint import LocalRelayEndpoint
from server.world.comms_probe import CommsProbeServer
from tools.scripts.network_address_fixture import encode_network_address
from tools.scripts.profile_sync_fixture import qword, result_records


@dataclass(frozen=True,repr=False)
class LocalDiscoveryProbe:
    endpoint: LocalRelayEndpoint
    admission: RelayAdmission
    user_id: int
    machine_id: int
    comms: CommsProbeServer | None = None

    def __post_init__(self):
        if not isinstance(self.endpoint,LocalRelayEndpoint) or not isinstance(self.admission,RelayAdmission):
            raise ValueError('local listener endpoint and credentials required')
        if self.endpoint.channel!=self.admission.channel:
            raise ValueError('discovery and relay channel mismatch')
        if self.comms is not None and not isinstance(self.comms,CommsProbeServer):
            raise ValueError('bound local Comms listener required')
        for value in (self.user_id,self.machine_id,self.admission.match_id,self.admission.session_word):
            _unsigned(value,64)
            if not value:raise ValueError('nonzero local session values required')

    def response(self):
        # The observed client accepted PLAYING but still stayed IN_PROGRESS.
        # This state alone does not initialize a transport or playable world.
        # One-member arrays use the native scalar representation (count one).
        # No claim of peer membership or remote authoritative host is made.
        records=result_records()
        for field,value in ((0xd4c0767a,self.admission.match_id),(0x1780ec1f,1),
                            (0xc56500f9,self.machine_id),(0xa2026379,self.admission.session_word),
                            (0x92cd7d5b,self.machine_id),(0x8c9ef2cf,1),(0x3a60fe52,self.user_id)):
            records+=qword(field,value)
        records+=struct.pack('>IIII',0x2a6acaad,0x1423add2,0xecbccdf8,0)
        for field in (0x6cd5d4f9,0xd404be52):
            records+=encode_network_address(field,self.endpoint.address_parts())
        records+=struct.pack('>IIii',0xae6eea84,0x36182e83,0,16)
        payload=self.admission.token
        if self.comms is not None:
            # Native ValidateServerReply copies this string to Match+98;
            # Blocking_ConnectToComms uses it for the WebSocket stream.
            endpoint=self.comms.endpoint().encode('ascii')+b'\0'
            records+=struct.pack('>IIii',0x62d10724,0x6e46752f,len(payload),len(endpoint))
            payload+=endpoint
        return gzip.compress(records+bytes(16)+payload,mtime=0)
