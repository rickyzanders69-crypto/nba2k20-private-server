from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import unittest

from server.mycareer.rewards import CareerRewardLedger, load_reward_policy
from server.research_server import ResearchServer


class CareerRewardTests(unittest.TestCase):
    def test_operator_grant_is_durable_deduplicated_and_separate_from_game_rewards(self):
        grant = dict(account='local-player', operation='upgrade-test-1', amount=100000)
        with ThreadPoolExecutor(max_workers=8) as executor:
            results = list(executor.map(lambda _: self.ledger.grant_test_vc(**grant), range(16)))
        self.assertEqual(sum(r['credited_vc'] for r in results), 100000)
        restarted = CareerRewardLedger(self.database, game_reward_vc=100000)
        self.assertEqual(restarted.balance('local-player'), 100000)
        self.assertEqual(restarted.grant_test_vc(**grant)['credited_vc'], 0)
        for changes in ({'amount': 1}, {'account': 'other-player'}):
            with self.assertRaises(ValueError):
                restarted.grant_test_vc(**(grant | changes))
        for amount in (True, 0, -1, 1000001):
            with self.assertRaises(ValueError):
                restarted.grant_test_vc(**(grant | {'operation': 'invalid', 'amount': amount}))
        self.assertEqual(restarted.balance('other-player'), 0)
        self.assertEqual(restarted.credit_completed_game(**self.game)['balance_vc'], 200000)

    def test_server_explicitly_loads_policy_without_crediting(self):
        with self.assertRaises(ValueError):
            ResearchServer(0, reward_ledger=self.database)
        with ResearchServer(0, profile_store=Path(self.directory.name) / 'profiles',
                            reward_ledger=self.database) as server:
            self.assertEqual(server.reward_ledger.game_reward_vc, 100000)
            self.assertEqual(server.reward_ledger.balance('local-player'), 0)

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.database = Path(self.directory.name) / 'rewards.sqlite3'
        self.ledger = CareerRewardLedger(self.database, game_reward_vc=100000)
        self.game = dict(account='local-player', career='career-1', season='rookie',
                         scheduled_game='schedule-001', competition='nba_regular',
                         completion_verified=True)

    def test_reward_survives_restart_and_retry(self):
        first = self.ledger.credit_completed_game(**self.game)
        self.assertEqual(first, dict(credited_vc=100000, duplicate=False, balance_vc=100000))
        restarted = CareerRewardLedger(self.database, game_reward_vc=200000)
        self.assertEqual(restarted.credit_completed_game(**self.game),
                         dict(credited_vc=0, duplicate=True, balance_vc=100000))

    def test_concurrent_retries_pay_once(self):
        with ThreadPoolExecutor(max_workers=8) as executor:
            results = list(executor.map(lambda _: self.ledger.credit_completed_game(**self.game), range(16)))
        self.assertEqual(sum(r['credited_vc'] for r in results), 100000)
        self.assertEqual(self.ledger.balance('local-player'), 100000)

    def test_distinct_schedule_games_and_accounts(self):
        self.ledger.credit_completed_game(**self.game)
        self.ledger.credit_completed_game(**{**self.game, 'scheduled_game': 'schedule-002'})
        self.ledger.credit_completed_game(**{**self.game, 'account': 'friend'})
        self.assertEqual(self.ledger.balance('local-player'), 200000)
        self.assertEqual(self.ledger.balance('friend'), 100000)

    def test_intro_quit_unverified_or_invalid_identity_cannot_pay(self):
        for change in ({'competition': 'prelude'}, {'competition': 'quit'},
                       {'completion_verified': False}, {'completion_verified': 1},
                       {'scheduled_game': ''}, {'account': '../other'}):
            with self.assertRaises(ValueError):
                self.ledger.credit_completed_game(**{**self.game, **change})
        self.assertEqual(self.ledger.balance('local-player'), 0)

    def test_repository_policy_and_invalid_policy(self):
        config = Path(__file__).resolve().parents[1] / 'configs/career-rewards.json'
        self.assertEqual(load_reward_policy(config), 100000)
        local = Path(self.directory.name) / 'policy.json'
        for body in ('{"completed_nba_game_vc":true}', '{"completed_nba_game_vc":-1}',
                     '{"completed_nba_game_vc":1000001}', '{}'):
            local.write_text(body)
            with self.assertRaises(ValueError):
                load_reward_policy(local)
