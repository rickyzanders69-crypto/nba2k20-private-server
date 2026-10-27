"""Loopback-only relay admission listener; not a playable world server.

No public binding or automatic discovery advertising. The caller owns the
listener lifetime and credentials. Application datagrams are rejected until
their transport and world semantics are implemented.
"""
import socketserver

from server.world.relay_admission import RelayAdmission, admit_connect


class _AdmissionHandler(socketserver.BaseRequestHandler):
    def handle(self):
        data, connection = self.request
        reply = admit_connect(data, self.server.admission)
        if reply is not None:
            connection.sendto(reply, self.client_address)


class RelayAdmissionServer(socketserver.UDPServer):
    # One excess byte distinguishes overlong datagrams even after truncation.
    max_packet_size = 33

    def __init__(self, admission: RelayAdmission, port=0):
        if not isinstance(admission, RelayAdmission):
            raise ValueError('local relay credentials required')
        if type(port) is not int or not 0 <= port <= 65535:
            raise ValueError('invalid local UDP port')
        self.admission = admission
        super().__init__(('127.0.0.1', port), _AdmissionHandler)
