from pathlib import Path
import tempfile
import unittest

from server.mycareer.badge_potential import CATEGORIES
from server.mycareer.full_potential import FullPotential
from server.mycareer.rewards import CareerRewardLedger


class FullPotentialTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.ledger = CareerRewardLedger(Path(folder.name)/'ledger.sqlite3', game_reward_vc=100000)
        self.policy = FullPotential(self.ledger)
        self.contract = dict(account='player', career='first', build_digest='a'*64,
            attribute_limits={1: (0, 50), 2: (3, 60)},
            badge_budgets=dict(zip(CATEGORIES, (4, 1, 0, 2))),
            badge_limits={'finish_a': {'category': 'FINISHING', 'costs': (0, 1, 2, 3, 4)},
                          'finish_b': {'category': 'FINISHING', 'costs': (0, 1, 2, 3)},
                          'shoot': {'category': 'SHOOTING', 'costs': (0, 1, 2)},
                          'defend': {'category': 'DEFENSE', 'costs': (0, 1, 2)}})

    def test_native_deltas_atomic_retry_restart_and_reallocation(self):
        self.policy.initialize_verified_build(**self.contract)
        args=dict(account='player',career='first')
        delta=[('finish_a',0,3),('shoot',0,1)]
        saved=self.policy.apply_badge_delta(**args,changes=delta)
        self.assertEqual(self.policy.apply_badge_delta(**args,changes=delta),saved)
        reopened=FullPotential(self.ledger)
        self.assertEqual(reopened.initialize_verified_build(**self.contract),saved)
        with self.assertRaises(ValueError):
            reopened.apply_badge_delta(**args,changes=[('finish_b',0,3),('defend',0,1)])
        self.assertEqual(reopened.snapshot(**args),saved)
        removed=reopened.apply_badge_delta(**args,changes=[('finish_a',3,0)])
        self.assertNotIn('finish_a',removed['allocations'])
        restored=reopened.apply_badge_delta(**args,changes=[('finish_a',0,3)])
        self.assertEqual(restored['allocations'],saved['allocations'])
        with self.assertRaises(ValueError):
            reopened.apply_badge_delta(**args,changes=[('finish_a',0,4)])
        self.assertEqual(self.ledger.balance('player'),0)

    def test_immediate_full_allowances_without_xp_games_or_vc_grant(self):
        result = self.policy.initialize_verified_build(**self.contract)
        self.assertEqual(result['attribute_upgrade_allowance'], 107)
        self.assertEqual(result['badge_available'], self.contract['badge_budgets'])
        self.assertEqual(self.ledger.balance('player'), 0)
        result = self.policy.allocate_badges(account='player', career='first',
            allocations={'finish_a': 4, 'shoot': 1, 'defend': 2}, expected_revision=0)
        self.assertEqual(result['badge_available'], dict.fromkeys(CATEGORIES, 0))
        self.assertEqual(self.ledger.balance('player'), 0)

    def test_restart_initialization_and_allocation_retries_preserve_choices(self):
        self.policy.initialize_verified_build(**self.contract)
        order = dict(account='player', career='first', allocations={'finish_a': 3}, expected_revision=0)
        expected = self.policy.allocate_badges(**order)
        self.assertEqual(self.policy.allocate_badges(**order), expected)
        restarted = FullPotential(self.ledger)
        self.assertEqual(restarted.initialize_verified_build(**self.contract), expected)
        moved = restarted.allocate_badges(account='player', career='first',
            allocations={'finish_b': 3, 'finish_a': 1}, expected_revision=1)
        self.assertEqual(moved['badge_spent']['FINISHING'], 4)
        with self.assertRaisesRegex(ValueError, 'stale'):
            restarted.allocate_badges(account='player', career='first', allocations={}, expected_revision=0)
        self.assertEqual(restarted.snapshot(account='player', career='first'), moved)

    def test_full_attribute_purchase_uses_normal_vc_and_survives_policy_retry(self):
        self.policy.initialize_verified_build(**self.contract)
        self.ledger.grant_test_vc(account='player', operation='upgrade-test', amount=20000)
        result = self.policy.attributes.purchase(account='player', career='first',
                                                 changes=[(1, 0, 50), (2, 3, 60)])
        self.assertEqual(result['charged_vc'], 10700)
        self.assertEqual(result['balance_vc'], 9300)
        restarted = FullPotential(self.ledger)
        restarted.initialize_verified_build(**self.contract)
        self.assertEqual(restarted.attributes.levels(account='player', career='first'), {1: 50, 2: 60})
        with self.assertRaises(ValueError):
            restarted.attributes.purchase(account='player', career='first', changes=[(1, 50, 51)])

    def test_builds_and_accounts_keep_separate_contracts_and_eligibility(self):
        first = self.policy.initialize_verified_build(**self.contract)
        other = dict(self.contract, career='second', build_digest='b'*64,
                     badge_budgets=dict(zip(CATEGORIES, (1, 0, 0, 0))),
                     attribute_limits={1: (0, 10)})
        second = self.policy.initialize_verified_build(**other)
        self.assertEqual(second['attribute_upgrade_allowance'], 10)
        for allocations in ({'finish_a': 2}, {'finish_b': 4}, {'unknown': 1}, {'shoot': 1}):
            with self.assertRaises(ValueError):
                self.policy.allocate_badges(account='player', career='second',
                                            allocations=allocations, expected_revision=0)
        self.assertEqual(self.policy.snapshot(account='player', career='first'), first)
        with self.assertRaises(ValueError):
            self.policy.snapshot(account='another-player', career='first')
        with self.assertRaises(ValueError):
            self.policy.initialize_verified_build(**dict(self.contract, build_digest='b'*64))

    def test_import_preserves_allocations_and_invalid_seed_creates_no_contract(self):
        imported = self.policy.initialize_verified_build(**self.contract, initial_allocations={'finish_a': 2})
        self.assertEqual(imported['badge_available']['FINISHING'], 2)
        records = self.policy.native_badge_budget_records(account='player', career='first',
                                                          verified_progress=dict.fromkeys(CATEGORIES, 0))
        self.assertEqual(len(records), 16*16)
        with self.assertRaises(ValueError):
            self.policy.initialize_verified_build(**dict(self.contract, career='bad'),
                                                  initial_allocations={'finish_a': 4, 'finish_b': 3})
        with self.assertRaises(ValueError):
            self.policy.snapshot(account='player', career='bad')
