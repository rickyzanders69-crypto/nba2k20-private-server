"""Typed loopback relay endpoints for the supported native address layout."""
from dataclasses import dataclass
from tools.scripts.network_address_fixture import NetworkAddressParts
from server.world.relay_admission import _unsigned


@dataclass(frozen=True)
class LocalRelayEndpoint:
    port: int
    channel: int

    def __post_init__(self):
        _unsigned(self.port,16)
        _unsigned(self.channel,16)
        if not self.port:
            raise ValueError('bound relay port required')

    def address_parts(self):
        # Native send-to calls htonl(address) and htons(first_word).
        # Broadcast/Connect use second_word as their packed channel.
        return NetworkAddressParts(0x7f000001,self.port,self.channel)
