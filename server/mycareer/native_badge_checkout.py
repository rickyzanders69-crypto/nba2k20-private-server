"""Native badge confirmation backed by verified build-specific contracts."""
import gzip
import json
from pathlib import Path
import struct

from server.mycareer.badge_updates import parse_badge_changes, NAME
from server.mycareer.full_potential import FullPotential
from server.mycareer.native_attribute_checkout import ACCOUNT
from tools.scripts.profile_sync_fixture import result_records


class NativeBadgeCheckout:
    def __init__(self, ledger, registry, contract_paths=(), *, resolve_contract=None):
        paths = list(contract_paths)
        if len(paths)>64 or (not paths and not callable(resolve_contract)):
            raise ValueError('bounded verified badge contracts required')
        self.policy = FullPotential(ledger)
        self.contracts = {}
        self.registry = registry
        self.resolve_contract = resolve_contract
        for path in paths:
            data = Path(path).read_bytes()
            if len(data)>65536:
                raise ValueError('badge contract exceeds bound')
            contract = json.loads(data)
            self.add_verified_contract(contract)

    def add_verified_contract(self, contract):
        career = contract['career_id']
        digest,caps = self.registry.attribute_caps(career)
        if digest != contract['registration_digest']:
            raise ValueError('badge contract identity mismatch')
        tiers = contract['tiers']
        if len(tiers)!=5 or len(set(tiers))!=5 or any(type(tier) is not int or not 0<tier<=0xffffffff for tier in tiers):
            raise ValueError('invalid native badge tier identifiers')
        attributes = {int(name):tuple(bounds) for name,bounds in contract['attribute_limits'].items()}
        if len(attributes)!=19 or any(name not in caps or bounds[1]!=caps[name] for name,bounds in attributes.items()):
            raise ValueError('badge contract attribute mismatch')
        limits = contract['badge_limits']
        if any(not name.isdecimal() or not 0<int(name)<=0xffffffff for name in limits):
            raise ValueError('invalid native badge identifiers')
        self.policy.initialize_verified_build(account=ACCOUNT,career=str(career),build_digest=digest,
            attribute_limits=attributes,badge_budgets=contract['badge_budgets'],badge_limits=limits)
        self.contracts[career] = contract

    def confirm(self, request):
        career,changes = parse_badge_changes(request)
        contract = self.contracts.get(career)
        if contract is None and self.resolve_contract is not None:
            build = self.registry._registered_build(career)[2]
            candidate = self.resolve_contract(career, build)
            if candidate.get('career_id') != career:
                raise ValueError('resolved badge career mismatch')
            self.add_verified_contract(candidate)
            contract = self.contracts[career]
        if contract is None:
            raise ValueError('unverified badge career')
        tiers = contract['tiers']
        try:
            decoded = [(str(name),tiers.index(before),tiers.index(after)) for name,before,after in changes]
        except ValueError:
            raise ValueError('unknown native badge tier') from None
        state = self.policy.apply_badge_delta(account=ACCOUNT,career=str(career),changes=decoded)
        records = [result_records(),self.policy.native_badge_budget_records(
            account=ACCOUNT,career=str(career),verified_progress=dict.fromkeys(state['badge_earned'],0))]
        # Return complete authoritative levels, including removals at tier zero.
        for name in sorted(contract['badge_limits'],key=int):
            level = state['allocations'].get(name,0)
            records.extend((struct.pack('>IIII',NAME,0x1423add2,int(name),0),
                            struct.pack('>IIII',0x748afde1,0x1423add2,tiers[level],0)))
        return gzip.compress(b''.join(records)+bytes(16),mtime=0)
