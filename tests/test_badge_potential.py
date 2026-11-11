import struct
import unittest

from server.mycareer.badge_potential import (
    CATEGORIES, CATEGORY, EARNED, PROGRESS, SPENT, full_budget_records,
)


class BadgePotentialTests(unittest.TestCase):
    def test_full_totals_preserve_spent_points_and_partial_progress(self):
        budgets = dict(zip(CATEGORIES, (14, 1, 11, 22)))
        earned = dict(zip(CATEGORIES, (5, 1, 0, 7)))
        spent = dict(zip(CATEGORIES, (3, 1, 0, 4)))
        progress = dict(zip(CATEGORIES, (125, 0, 10, 500)))
        raw = full_budget_records(budgets=budgets, earned=earned,
                                  spent=spent, progress=progress)
        groups = {}
        for offset in range(0, len(raw), 16):
            field, marker = struct.unpack_from('>II', raw, offset)
            value = struct.unpack_from('>I' if marker == 0x1423ADD2 else '>Q', raw, offset+8)[0]
            groups.setdefault(field, []).append(value)
        self.assertEqual(set(groups), {CATEGORY, EARNED, SPENT, PROGRESS})
        self.assertEqual(groups[CATEGORY], [0x992A275B, 0x50A4FF71, 0x520BC7BA, 0xE4E00B6F])
        self.assertEqual(groups[EARNED], list(budgets.values()))
        self.assertEqual(groups[SPENT], list(spent.values()))
        self.assertEqual(groups[PROGRESS], list(progress.values()))
        self.assertEqual(raw, full_budget_records(budgets=budgets, earned=budgets,
                                                 spent=spent, progress=progress))

    def test_invalid_or_unverified_category_accounting_rejected(self):
        zeros = dict.fromkeys(CATEGORIES, 0)
        for invalid in ({}, dict.fromkeys(CATEGORIES, True),
                        dict.fromkeys(CATEGORIES, 101), dict.fromkeys(CATEGORIES, -1)):
            with self.assertRaises(ValueError):
                full_budget_records(budgets=invalid, earned=zeros, spent=zeros, progress=zeros)
        with self.assertRaises(ValueError):
            full_budget_records(budgets=zeros, earned=zeros,
                                spent=dict.fromkeys(CATEGORIES, 1), progress=zeros)
