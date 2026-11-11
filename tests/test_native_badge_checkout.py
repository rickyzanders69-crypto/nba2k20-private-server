import gzip
import json
from pathlib import Path
import struct
import tempfile
import unittest
from server.mycareer.native_badge_checkout import NativeBadgeCheckout
from server.mycareer.native_attribute_checkout import ACCOUNT
from server.mycareer.rewards import CareerRewardLedger
from tests.test_badge_updates import request

class VerifiedRegistry:
    def attribute_caps(self, career):
        if career!=3:raise ValueError('unknown career')
        return 'a'*64,dict.fromkeys(range(1,20),50)

class NativeBadgeCheckoutTests(unittest.TestCase):
    def test_confirmation_response_restart_retry_and_reject_bad_tier(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);ledger=CareerRewardLedger(root/'vc.sqlite3',game_reward_vc=100000)
            path=root/'contract.json'
            path.write_text(json.dumps(dict(career_id=3,registration_digest='a'*64,
                tiers=[456,789,790,791,792],attribute_limits={str(n):[0,50] for n in range(1,20)},
                badge_budgets=dict(FINISHING=2,SHOOTING=0,PLAYMAKING=0,DEFENSE=0),
                badge_limits={'123':dict(category='FINISHING',costs=[0,1,2])})))
            checkout=NativeBadgeCheckout(ledger,VerifiedRegistry(),[path])
            first=checkout.confirm(request())
            raw=gzip.decompress(first)
            self.assertIn(struct.pack('>IIII',0x748afde1,0x1423add2,789,0),raw)
            self.assertEqual(checkout.confirm(request()),first)
            reopened=NativeBadgeCheckout(ledger,VerifiedRegistry(),[path])
            self.assertEqual(reopened.confirm(request()),first)
            bad=request().replace(struct.pack('>IIII',0x3d727b25,0x1423add2,789,0),
                                  struct.pack('>IIII',0x3d727b25,0x1423add2,792,0))
            with self.assertRaises(ValueError):reopened.confirm(bad)
            state=reopened.policy.snapshot(account=ACCOUNT,career='3')
            self.assertEqual(state['allocations'],{'123':1})
            self.assertEqual(state['badge_spent']['FINISHING'],1)
            self.assertEqual(ledger.balance(ACCOUNT),0)

    def test_resolver_handles_multiple_builds_and_restart_without_manual_paths(self):
        class Registry:
            def attribute_caps(self, career):
                if career not in (3,4):raise ValueError('unknown career')
                return str(career)*64,dict.fromkeys(range(1,20),50)
            def _registered_build(self, career):
                self.attribute_caps(career)
                return career-1,str(career)*64,bytes([career])
        calls=[]
        def resolve(career,build):
            self.assertEqual(build,bytes([career]));calls.append(career)
            return dict(career_id=career,registration_digest=str(career)*64,
                tiers=[456,789,790,791,792],attribute_limits={str(n):[0,50] for n in range(1,20)},
                badge_budgets=dict(FINISHING=career,SHOOTING=0,PLAYMAKING=0,DEFENSE=0),
                badge_limits={'123':dict(category='FINISHING',costs=[0,1,2])})
        with tempfile.TemporaryDirectory() as directory:
            ledger=CareerRewardLedger(Path(directory)/'vc.sqlite3',game_reward_vc=100000)
            checkout=NativeBadgeCheckout(ledger,Registry(),resolve_contract=resolve)
            requests=[request(),request().replace(struct.pack('>IIQ',0xd5e5f21d,0x3d9e5089,3),
                                                 struct.pack('>IIQ',0xd5e5f21d,0x3d9e5089,4))]
            for raw in requests:checkout.confirm(raw)
            self.assertEqual(calls,[3,4])
            reopened=NativeBadgeCheckout(ledger,Registry(),resolve_contract=resolve)
            for raw in requests:reopened.confirm(raw)
            for career in (3,4):
                state=reopened.policy.snapshot(account=ACCOUNT,career=str(career))
                self.assertEqual(state['allocations'],{'123':1})
                self.assertEqual(state['badge_earned']['FINISHING'],career)
