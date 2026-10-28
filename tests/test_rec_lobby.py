import concurrent.futures
import struct
import unittest
from server.world.hello import ENVELOPE
from server.world.rec_lobby import COMMAND_PACKET,PROAM_WALKON,RecLobbyService,decode_rec_entry


def entry(machine=13,request=99,activity=PROAM_WALKON,extra=b''):
    fields=struct.pack('>IIII',0x68b693b2,0x1423add2,activity,0)
    fields+=struct.pack('>IIII',0xb18f14ce,0x1423add2,0x5bb78c48,0)+extra+bytes(16)
    body=struct.pack('>QQI',request,0,len(fields))+fields
    return ENVELOPE.pack(16+len(body),COMMAND_PACKET,machine)+body


class RecLobbyTests(unittest.TestCase):
    def test_connection_ownership_and_expired_ticket(self):
        now=[0];service=RecLobbyService(clock=lambda:now[0],lease_seconds=5)
        first,second=object(),object()
        ticket=service.join(42,owner=first)
        with self.assertRaises(ValueError):service.join(42,owner=second)
        service.leave(42,owner=second)
        self.assertEqual(service.ticket(42,owner=first),ticket)
        self.assertIsNone(service.ticket(42,owner=second))
        now[0]=5
        self.assertIsNone(service.ticket(42,owner=first))
        service.join(42,owner=second)
        service.leave(42,owner=first)
        self.assertEqual(service.metadata()['reserved_players'],1)

    def test_native_entry_layout_requires_owned_exact_command(self):
        self.assertEqual(decode_rec_entry(entry(),13),99)
        duplicate=struct.pack('>IIII',0x68b693b2,0x1423add2,PROAM_WALKON,0)
        for packet in (entry(machine=14),entry(request=0),entry(activity=1),
                       entry(extra=duplicate),entry()[:-1],entry()+b'x'):
            with self.assertRaises(ValueError):decode_rec_entry(packet,13)
        invalid=bytearray(entry());struct.pack_into('>Q',invalid,24,1)
        with self.assertRaises(ValueError):decode_rec_entry(bytes(invalid),13)
        for machine in (0,True,-1,2**64):
            with self.assertRaises(ValueError):decode_rec_entry(entry(),machine)

    def test_ten_players_get_unique_balanced_slots_and_no_premature_match(self):
        service=RecLobbyService()
        tickets=[service.join(i) for i in range(1,11)]
        self.assertEqual(len({t.lobby_id for t in tickets}),1)
        self.assertEqual({t.slot for t in tickets},set(range(10)))
        self.assertEqual([t.team for t in tickets], [0,1]*5)
        self.assertTrue(all(t.state=='waiting-for-players' for t in tickets[:-1]))
        self.assertEqual(tickets[-1].state,'ready-for-host')
        self.assertFalse(service.metadata()['game_host_implemented'])
        self.assertNotEqual(service.join(11).lobby_id,tickets[0].lobby_id)
        self.assertEqual(service.join(1).slot,tickets[0].slot)
        self.assertEqual(service.metadata()['reserved_players'],11)

    def test_departure_expiry_capacity_and_concurrent_retries(self):
        now=[10.0];service=RecLobbyService(max_lobbies=1,lease_seconds=5,clock=lambda:now[0])
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as workers:
            tickets=list(workers.map(service.join,[1]*20))
        self.assertEqual(len({(t.lobby_id,t.slot) for t in tickets}),1)
        for user in range(2,11):service.join(user)
        with self.assertRaises(ValueError):service.join(11)
        service.leave(3);self.assertEqual(service.join(11).slot,1)
        now[0]=15.0
        self.assertEqual(service.metadata()['reserved_players'],0)
        self.assertEqual(service.metadata()['lobbies'],0)
        for bad in (0,True,-1,2**64):
            with self.assertRaises(ValueError):service.join(bad)
