"""Persistent full-potential policy for internally verified build contracts.

No XP, season, overall-rating or game-count gates. Native contract acquisition
and transport are separate: never construct these limits from a checkout cart.
"""
from contextlib import closing
import json
import re
import hashlib

from server.mycareer.attribute_purchases import AttributePurchases, canonical
from server.mycareer.badge_potential import CATEGORIES, full_budget_records


class FullPotential:
    def __init__(self, ledger):
        self.ledger = ledger
        self.attributes = AttributePurchases(ledger)
        with closing(ledger._connect()) as connection:
            connection.execute('''CREATE TABLE IF NOT EXISTS full_potential_contracts (
                account TEXT NOT NULL, career TEXT NOT NULL, contract TEXT NOT NULL,
                PRIMARY KEY(account,career))''')
            connection.execute('''CREATE TABLE IF NOT EXISTS full_potential_badges (
                account TEXT NOT NULL, career TEXT NOT NULL,
                allocations TEXT NOT NULL, revision INTEGER NOT NULL,
                PRIMARY KEY(account,career))''')
            connection.execute('''CREATE TABLE IF NOT EXISTS badge_delta_receipts (
                account TEXT NOT NULL, career TEXT NOT NULL, digest TEXT NOT NULL,
                PRIMARY KEY(account,career,digest))''')
            connection.commit()

    def initialize_verified_build(self, *, account, career, build_digest,
                                  attribute_limits, badge_budgets, badge_limits,
                                  initial_allocations=None):
        """Internal creation/import operation; exact retries never reset state.

        badge_limits maps each eligible badge to category and cumulative costs
        for its legal tiers, including tier zero. The source must be verified
        native build data, not a client request to unlock extra tiers.
        """
        account, career = self.ledger._identifier(account), self.ledger._identifier(career)
        if not isinstance(build_digest, str) or not re.fullmatch('[0-9a-f]{64}', build_digest):
            raise ValueError('verified build digest required')
        if not isinstance(attribute_limits, dict) or not 1 <= len(attribute_limits) <= 24:
            raise ValueError('verified attributes required')
        attributes = {}
        for name, pair in attribute_limits.items():
            if type(name) is not int or not 1 <= name <= 0xFFFFFFFF:
                raise ValueError('invalid attribute name')
            if not isinstance(pair, tuple) or len(pair) != 2:
                raise ValueError('verified attribute bounds required')
            baseline, maximum = pair
            if any(type(value) is not int for value in pair) or not 0 <= baseline <= maximum <= 75:
                raise ValueError('invalid attribute potential')
            attributes[str(name)] = [baseline, maximum]
        if not isinstance(badge_budgets, dict) or set(badge_budgets) != set(CATEGORIES):
            raise ValueError('verified badge category budgets required')
        if any(type(value) is not int or not 0 <= value <= 100 for value in badge_budgets.values()):
            raise ValueError('invalid badge budget')
        if not isinstance(badge_limits, dict) or len(badge_limits) > 128:
            raise ValueError('verified badge eligibility required')
        badges = {}
        for name, entry in badge_limits.items():
            name = self.ledger._identifier(name)
            if not isinstance(entry, dict) or set(entry) != {'category', 'costs'}:
                raise ValueError('invalid badge eligibility')
            category, costs = entry['category'], entry['costs']
            if category not in CATEGORIES or not isinstance(costs, (tuple, list)) or not 2 <= len(costs) <= 5:
                raise ValueError('invalid badge tiers')
            if any(type(cost) is not int or not 0 <= cost <= 100 for cost in costs):
                raise ValueError('invalid badge tier costs')
            if costs[0] != 0 or list(costs) != sorted(costs):
                raise ValueError('invalid badge tier costs')
            badges[name] = {'category': category, 'costs': list(costs)}
        contract = {'digest': build_digest, 'attributes': attributes,
                    'budgets': dict(badge_budgets), 'badges': badges}
        allocations = self._allocation(contract, {} if initial_allocations is None else initial_allocations)
        encoded = canonical(contract)
        attribute_rows = sorted((int(name), *bounds) for name, bounds in attributes.items())
        attribute_seed = canonical(attribute_rows)
        with closing(self.ledger._connect()) as connection:
            try:
                connection.execute('BEGIN IMMEDIATE')
                previous = connection.execute('''SELECT contract FROM full_potential_contracts
                    WHERE account=? AND career=?''', (account, career)).fetchone()
                previous_attributes = connection.execute('''SELECT seed FROM attribute_contracts
                    WHERE account=? AND career=?''', (account, career)).fetchone()
                if previous_attributes is not None and previous_attributes != (attribute_seed,):
                    raise ValueError('career already has different verified attribute limits')
                if previous_attributes is None:
                    connection.execute('INSERT INTO attribute_contracts VALUES (?,?,?)',
                                       (account, career, attribute_seed))
                    connection.executemany('INSERT INTO attribute_levels VALUES (?,?,?,?,?)',
                                           [(account, career, *row) for row in attribute_rows])
                if previous is None:
                    connection.execute('INSERT INTO full_potential_contracts VALUES (?,?,?)',
                                       (account, career, encoded))
                    connection.execute('INSERT INTO full_potential_badges VALUES (?,?,?,0)',
                                       (account, career, canonical(allocations)))
                elif previous != (encoded,):
                    raise ValueError('career already belongs to another potential contract')
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
        return self.snapshot(account=account, career=career)

    @staticmethod
    def _allocation(contract, allocations):
        if not isinstance(allocations, dict) or len(allocations) > 128:
            raise ValueError('invalid badge allocation')
        result = {}
        spent = dict.fromkeys(CATEGORIES, 0)
        for name, tier in allocations.items():
            badge = contract['badges'].get(name)
            if badge is None or type(tier) is not int or not 0 <= tier < len(badge['costs']):
                raise ValueError('badge tier is not eligible for this build')
            spent[badge['category']] += badge['costs'][tier]
            if tier:
                result[name] = tier
        if any(spent[category] > contract['budgets'][category] for category in CATEGORIES):
            raise ValueError('badge allocation exceeds build budget')
        return result

    @staticmethod
    def _read(connection, account, career):
        row = connection.execute('''SELECT c.contract,b.allocations,b.revision
            FROM full_potential_contracts c JOIN full_potential_badges b
            USING(account,career) WHERE c.account=? AND c.career=?''', (account, career)).fetchone()
        if row is None:
            raise ValueError('unknown verified potential contract')
        return json.loads(row[0]), json.loads(row[1]), row[2]

    def allocate_badges(self, *, account, career, allocations, expected_revision):
        """Replace the complete allocation; allow immediate legal reallocation.

        Revision checking prevents a stale menu from undoing a newer allocation.
        Retrying the already committed allocation is harmless and costs no VC.
        """
        account, career = self.ledger._identifier(account), self.ledger._identifier(career)
        if type(expected_revision) is not int or expected_revision < 0:
            raise ValueError('invalid badge revision')
        with closing(self.ledger._connect()) as connection:
            try:
                connection.execute('BEGIN IMMEDIATE')
                contract, previous, revision = self._read(connection, account, career)
                desired = self._allocation(contract, allocations)
                if desired != previous:
                    if expected_revision != revision:
                        raise ValueError('stale badge allocation')
                    connection.execute('''UPDATE full_potential_badges SET allocations=?,revision=revision+1
                        WHERE account=? AND career=?''', (canonical(desired), account, career))
                elif expected_revision not in (revision, revision-1):
                    raise ValueError('stale badge allocation')
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
        return self.snapshot(account=account, career=career)

    def snapshot(self, *, account, career):
        account, career = self.ledger._identifier(account), self.ledger._identifier(career)
        with closing(self.ledger._connect()) as connection:
            contract, allocations, revision = self._read(connection, account, career)
        self._allocation(contract, allocations)
        spent = dict.fromkeys(CATEGORIES, 0)
        for name, tier in allocations.items():
            badge = contract['badges'][name]
            spent[badge['category']] += badge['costs'][tier]
        return {'build_digest': contract['digest'], 'attribute_limits': contract['attributes'],
                'attribute_upgrade_allowance': sum(maximum-baseline for baseline, maximum
                                                   in contract['attributes'].values()),
                'badge_earned': contract['budgets'], 'badge_spent': spent,
                'badge_available': {category: contract['budgets'][category]-spent[category]
                                    for category in CATEGORIES},
                'allocations': allocations, 'revision': revision}

    def apply_badge_delta(self, *, account, career, changes):
        """Atomically validate native previous tiers and commit an entire cart."""
        account, career = self.ledger._identifier(account), self.ledger._identifier(career)
        if not isinstance(changes, list) or not 1 <= len(changes) <= 94:
            raise ValueError('invalid badge delta')
        normalized = []
        for name, previous, target in changes:
            name = self.ledger._identifier(name)
            if any(type(value) is not int for value in (previous,target)) or not 0 <= previous <= 4 or not 0 <= target <= 4 or previous == target:
                raise ValueError('invalid badge delta tiers')
            normalized.append((name,previous,target))
        if len({name for name,_,_ in normalized}) != len(normalized):
            raise ValueError('duplicate badge delta')
        digest = hashlib.sha256(canonical(sorted(normalized)).encode()).hexdigest()
        with closing(self.ledger._connect()) as connection:
            try:
                connection.execute('BEGIN IMMEDIATE')
                contract, allocations, _ = self._read(connection,account,career)
                receipt = connection.execute('SELECT 1 FROM badge_delta_receipts WHERE account=? AND career=? AND digest=?',
                                             (account,career,digest)).fetchone()
                at_previous = all(allocations.get(name,0) == previous for name,previous,_ in normalized)
                at_target = all(allocations.get(name,0) == target for name,_,target in normalized)
                if at_previous:
                    for name,previous,target in normalized:
                        if name not in contract['badges'] or allocations.get(name,0) != previous:
                            raise ValueError('stale or ineligible badge change')
                        allocations[name] = target
                    desired = self._allocation(contract,allocations)
                    connection.execute('UPDATE full_potential_badges SET allocations=?,revision=revision+1 WHERE account=? AND career=?',
                                       (canonical(desired),account,career))
                    connection.execute('INSERT OR IGNORE INTO badge_delta_receipts VALUES (?,?,?)',(account,career,digest))
                elif not receipt or not at_target:
                    raise ValueError('stale badge change')
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
        return self.snapshot(account=account,career=career)

    def native_badge_budget_records(self, *, account, career, verified_progress):
        state = self.snapshot(account=account, career=career)
        return full_budget_records(budgets=state['badge_earned'], earned=state['badge_earned'],
                                   spent=state['badge_spent'], progress=verified_progress)
