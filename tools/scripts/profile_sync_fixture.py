"""Opt-in loopback profile response fixtures, not complete online authentication.

Framing was accepted in the recorded PC build. Arbitrary bundles and gameplay
semantics remain unverified. No credential validation, upload persistence or game writes.
"""
import gzip
import struct

from server.profile_store import validate_online_bundle
from tools.scripts.service_fixture import _build_entries

SUCCESS = 0x504521A8
ROUTES = {'/Session/login', '/research/account-data',
          '/research/userdata-enumerate', '/research/userdata-download'}
STORE_PROBE_SERVICES = ((0xCD58A443, '/research/store-catalog-probe'),
                        (0xC39A9528, '/research/store-inventory-probe'),
                        (0x8F8F3E0C, '/research/store-layout-probe'),
                        (0xDCB93DA1, '/research/clothing-checkout'))
STORE_PROBE_ROUTES = frozenset(uri for _, uri in STORE_PROBE_SERVICES)


def result_records(value=SUCCESS):
    return struct.pack('>IIII', 0xE3920695, 0x1423ADD2, value, 0)


def qword(field, value):
    return struct.pack('>IIQ', field, 0x3D9E5089, value)


class ProfileSyncFixture:
    def __init__(self, bundle=None, *, session_update=False, upload_probe=False, store=None, name_validation=False, vc_probe=False, upgrade_price_probe=False, career_create_probe=False, career_registration=False, attribute_prices=False, attribute_purchase_probe=False, attribute_purchase=False, neighborhood_probe=False, store_probe=False, badge_update_probe=False):
        self.routes = frozenset(ROUTES | ({'/Session/update'} if session_update else set()))
        if store is not None and (bundle is not None or upload_probe):
            raise ValueError("store cannot be combined with fixture/probe")
        self.store = store
        self.badge_update_probe = badge_update_probe
        if badge_update_probe:
            if store is None:raise ValueError('badge probe requires profile storage')
            self.routes = self.routes | {'/research/badge-update-probe'}
        if store_probe and store is None:
            raise ValueError('store probe requires profile storage')
        self.store_probe = store_probe
        if store_probe:
            self.routes = self.routes | STORE_PROBE_ROUTES
        if name_validation and store is None:
            raise ValueError('name validation experiment requires profile storage')
        self.neighborhood_probe = neighborhood_probe
        if neighborhood_probe:
            self.routes = self.routes | {'/research/world-search-probe'}
        self.name_validation = name_validation
        if vc_probe and store is None:
            raise ValueError('VC probe requires profile storage')
        self.vc_probe = vc_probe
        if upgrade_price_probe and not vc_probe:
            raise ValueError('upgrade price probe requires VC probe')
        self.upgrade_price_probe = upgrade_price_probe
        if attribute_prices and (not career_registration or not vc_probe):
            raise ValueError('attribute prices require registration and VC transport')
        self.attribute_prices = attribute_prices
        if attribute_purchase_probe and not attribute_prices:
            raise ValueError('attribute purchase probe requires attribute prices')
        self.attribute_purchase_probe = attribute_purchase_probe
        if attribute_purchase and (not attribute_prices or attribute_purchase_probe):
            raise ValueError('purchases require prices and exclude negative probe')
        self.attribute_purchase = attribute_purchase
        if attribute_purchase:
            self.routes = self.routes | {'/research/attribute-purchase'}
        if attribute_purchase_probe:
            self.routes = self.routes | {'/research/attribute-purchase-probe'}
        if attribute_prices:
            self.routes = self.routes | {'/research/attribute-prices'}
        if career_create_probe and store is None:
            raise ValueError('career creation probe requires profile storage')
        if career_registration and (store is None or career_create_probe):
            raise ValueError("registration requires storage and excludes negative probe")
        self.career_registration = career_registration
        if career_registration:
            self.routes = self.routes | {"/research/career-register"}
        self.career_create_probe = career_create_probe
        if career_create_probe:
            self.routes = self.routes | {'/research/career-create-probe'}
        if upgrade_price_probe:
            self.routes = self.routes | {'/research/upgrade-price-probe'}
        if vc_probe:
            self.routes = self.routes | {'/research/vc-balance', '/research/vc-earn-probe'}
        if name_validation:
            self.routes = self.routes | {'/research/name-validation'}
        self.upload_probe = upload_probe
        if upload_probe:
            self.routes = (self.routes - {'/research/userdata-download'}) | {'/research/userdata-upload'}
        if store is not None:
            self.routes = self.routes | {'/research/userdata-upload'}
            self.bundle = None
        else:
            self.bundle = bytes(bundle)
            validate_online_bundle(self.bundle)

    def response(self, path, port, *, upload_committed=False, vc_balance=0):
        """Return (metadata length, body); gzip is a protocol envelope."""
        if path not in self.routes:
            raise ValueError('unknown profile fixture route')
        if not 1 <= port <= 65535:
            raise ValueError('invalid loopback port')
        if path in ('/research/career-register', '/research/attribute-prices', '/research/attribute-purchase'):
            raise ValueError('registration must commit through dedicated handler')
        bundle = self.store.read() if self.store is not None else self.bundle
        records = result_records()
        payload = b''
        if path == '/Session/login' or (path == '/Session/update' and (self.upgrade_price_probe or self.career_create_probe or self.career_registration or self.neighborhood_probe or self.store_probe or self.badge_update_probe)):
            entries = ((0x010A933A, '/research/account-data'),
                       (0x8C8B8BF4, '/research/userdata-enumerate'),
                       (0xCA7A1109, '/research/userdata-download'))
            if self.upload_probe:
                entries = entries[:2] + ((0x8290B650, '/research/userdata-upload'),)
            elif self.store is not None:
                entries += ((0x8290B650, '/research/userdata-upload'),)
            if self.name_validation:
                entries += ((0x0635C793, '/research/name-validation'),)
            if self.vc_probe:
                entries += ((0x8623772D, '/research/vc-balance'),
                            (0x8C262990, '/research/vc-balance'),
                            (0x5008DCB8, '/research/vc-earn-probe'))
            if self.upgrade_price_probe:
                entries += ((0x5978B00C, '/research/upgrade-price-probe'),)
                if not self.attribute_prices:
                    entries += ((0x6DCBB27D, '/research/upgrade-price-probe'),)
            if self.attribute_prices:
                entries += ((0x6DCBB27D, '/research/attribute-prices'),)
            if self.attribute_purchase_probe:
                entries += ((0x853DA8F7, '/research/attribute-purchase-probe'),)
            if self.attribute_purchase:
                entries += ((0x853DA8F7, '/research/attribute-purchase'),)
            if self.neighborhood_probe:
                entries += ((0xA7CFB52A, '/research/world-search-probe'),)
            if self.store_probe:
                entries += STORE_PROBE_SERVICES
            if self.career_create_probe:
                entries += ((0xEF890E83, '/research/career-create-probe'),)
            if self.career_registration:
                entries += ((0xEF890E83, '/research/career-register'),)
            if self.badge_update_probe:
                entries += ((0x83B654D4, '/research/badge-update-probe'),)
            catalog = _build_entries(tuple((key, f'http://127.0.0.1:{port}{uri}'.encode())
                                           for key, uri in entries))
            records += qword(0xDA780E45, 1)
            records += struct.pack('>IIii', 0xB5017D25, 0x36182E83, 0, len(catalog))
            payload = catalog
        elif path == '/Session/update':
            # Shared completion handler requires a nonzero key; omit optional
            # catalog so renewal does not replace the installed service table.
            records += qword(0xDA780E45, 1)
        elif path == '/research/userdata-enumerate':
            empty = self.upload_probe or bundle is None
            records += qword(0xBCA73CB1, 0 if empty else 1)
            if not empty:
                records += qword(0x38144069, len(bundle))
                records += qword(0xCAB9AB81, 1)
        elif path == '/research/userdata-upload':
            # Transport probe only: no retained upload and never SUCCESS.
            if self.store is not None and not upload_committed:
                raise ValueError('upload requires verified commit before acknowledgement')
            records = result_records(SUCCESS if upload_committed else 0x0BADC0DE)
        elif path == '/research/userdata-download':
            if bundle is None:
                raise LookupError('no stored profile')
            records += qword(0x53D25BE9, len(bundle))
        elif path in ('/research/vc-balance', '/research/vc-earn-probe'):
            if type(vc_balance) is not int or not 0 <= vc_balance <= 0x7FFFFFFFFFFFFFFF:
                raise ValueError('invalid private VC balance')
            if path == '/research/vc-earn-probe':
                records = result_records(0x0BADC0DE)
            records += qword(0x93B1E1E4, vc_balance)
        elif path in STORE_PROBE_ROUTES:
            # Request-shape diagnostic only. Never invent items or ownership.
            records = result_records(0x0BADC0DE)
        elif path in ('/research/upgrade-price-probe', '/research/career-create-probe',
                      '/research/attribute-purchase-probe', '/research/world-search-probe'):
            # No invented quote and no purchase acknowledgement.
            records = result_records(0x0BADC0DE)
        metadata = gzip.compress(records + bytes(16) + payload, mtime=0)
        body = metadata + (bundle if path == '/research/userdata-download' else b'')
        return len(metadata), body
