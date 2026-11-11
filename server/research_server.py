"""Loopback fixture transport. Does not implement NBA 2K20 authentication/gameplay."""

import argparse
import gzip
import json
import struct
import sqlite3
import threading
from pathlib import Path
from tools.scripts.profile_bundle import MAX_BYTES
from server.profile_store import LocalProfileStore
from server.mycareer.registration import LocalCareerRegistration, AutomaticCareerRegistration
from server.mycareer.pricing import attribute_price_response, VC_PER_POINT
from server.mycareer.native_attribute_checkout import NativeAttributeCheckout
from server.stores.native_boost_checkout import NativeBoostCheckout, is_boost_checkout
from server.name_validation import name_validation_response
from server.mycareer.rewards import CareerRewardLedger, load_reward_policy
from tools.scripts.profile_sync_fixture import ProfileSyncFixture, STORE_PROBE_ROUTES
from tools.scripts.response_fixture import inspect_response_fixture
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from tools.scripts.service_fixture import build_demo_fixture, inspect_service_fixture
from tools.scripts.login_fixture import build_demo_login_fixture


class ResearchServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port=20218, *, negative_login=False, missing_session_key=False,
                 negative_account_data=False, minimal_account_data=False, profile_bundle=None,
                 session_update=False, upload_probe=False, profile_store=None, name_validation=False,
                 reward_ledger=None, reward_policy=None, vc_probe=False, upgrade_price_probe=False,
                 career_create_probe=False, career_registration_db=None, career_registration_operation=None, career_registration_owner=None,
                 creation_potential=None, badge_update_probe=False, badge_update_contracts=None, badge_contract_resolver=None,
                 attribute_prices=False, attribute_purchase_probe=False, attribute_purchase_limits=None, neighborhood_probe=False, store_probe=False, store_catalog_path=None, store_layout_path=None, clothing_checkout=False, store_career_id=None, shoe_store=False, nba_store=False, tattoo_store=False, tattoo_checkout=False, appearance_uploads=False, wheels_store=False, boost_prices=None):
        # Binding is deliberately fixed; there is no option to expose it remotely.
        if sum((negative_login, missing_session_key, negative_account_data, minimal_account_data, profile_bundle is not None, profile_store is not None)) > 1:
            raise ValueError("choose only one protocol probe")
        if upload_probe and profile_store is not None:
            raise ValueError("upload failure probe cannot use a profile store")
        if (session_update or upload_probe) and profile_bundle is None and profile_store is None:
            raise ValueError("session/update probes require a private profile bundle")
        self.profile_store = LocalProfileStore(profile_store) if profile_store is not None else None
        if type(appearance_uploads) is not bool or (appearance_uploads and self.profile_store is None):
            raise ValueError('appearance uploads require profile storage')
        self.appearance_uploads = None
        if appearance_uploads:
            from server.appearance_uploads import LocalAppearanceUploads
            self.appearance_uploads = LocalAppearanceUploads(self.profile_store.directory / 'appearance')
        if reward_ledger is not None and self.profile_store is None:
            raise ValueError('reward ledger requires profile storage')
        if reward_policy is not None and reward_ledger is None:
            raise ValueError('reward policy requires a reward ledger')
        self.reward_ledger = None
        if vc_probe and reward_ledger is None:
            raise ValueError('VC probe requires a private reward ledger')
        self.vc_probe = vc_probe
        self.vc_request_shape = None
        if upgrade_price_probe and not vc_probe:
            raise ValueError('upgrade price probe requires VC probe')
        self.upgrade_price_shape = None
        if career_create_probe and self.profile_store is None:
            raise ValueError('career creation probe requires profile storage')
        if career_registration_operation is not None and career_registration_owner is not None:
            raise ValueError("choose automatic owner or explicit operation")
        if (career_registration_db is None) != (career_registration_operation is None and career_registration_owner is None):
            raise ValueError("registration database and operation must be supplied together")
        if career_registration_db is not None and (self.profile_store is None or career_create_probe):
            raise ValueError("registration requires profile storage and excludes negative probe")
        if creation_potential is not None and career_registration_db is None:
            raise ValueError('creation potential requires a controlled registration operation')
        if badge_update_probe and career_registration_db is None:
            raise ValueError('badge probe requires a career registry')
        self.career_registration = (LocalCareerRegistration(career_registration_db, career_registration_operation,
                                                           creation_potential=creation_potential)
                                    if career_registration_operation is not None else None)
        if career_registration_owner is not None:
            self.career_registration = AutomaticCareerRegistration(career_registration_db,career_registration_owner,creation_potential=creation_potential)
        if attribute_prices and (self.career_registration is None or not vc_probe):
            raise ValueError('attribute prices require registration and VC transport')
        self.attribute_prices = attribute_prices
        if attribute_purchase_probe and not attribute_prices:
            raise ValueError('attribute purchase probe requires attribute prices')
        self.attribute_purchase_shape = None
        self.attribute_purchase_successes = 0
        self.attribute_purchase_rejection = None
        self.attribute_quote_rejection = None
        if neighborhood_probe and self.profile_store is None:
            raise ValueError('Neighborhood probe requires profile storage')
        self.neighborhood_shape = None
        if store_probe and self.profile_store is None:
            raise ValueError('store probe requires profile storage')
        self.store_shapes = {}
        if store_catalog_path is not None and (not store_probe or self.profile_store is None):
            raise ValueError('store catalog requires store routing and profile storage')
        from server.stores.catalog import NativeStoreCatalog, NativeStoreLayout
        if shoe_store and store_catalog_path is None:
            raise ValueError('shoe store requires a reviewed catalog')
        self.store_catalog = NativeStoreCatalog(store_catalog_path, shoe_store=shoe_store,nba_store=nba_store,tattoo_store=tattoo_store,wheels_store=wheels_store) if store_catalog_path is not None else None
        self.store_catalog_responses = 0
        self.store_checkout_shape = None
        if store_layout_path is not None and self.store_catalog is None:
            raise ValueError('store layout requires an explicit catalog')
        self.store_layout = NativeStoreLayout(store_layout_path) if store_layout_path is not None else None
        if type(wheels_store) is not bool:
            raise ValueError('invalid Wheels mode')
        if wheels_store:
            import json
            if self.store_catalog is None or self.store_layout is None:
                raise ValueError('Wheels browsing requires catalog and layout')
            from server.stores.catalog import validate_wheels_catalog_binding
            validate_wheels_catalog_binding(store_catalog_path, store_layout_path)
        self.store_layout_responses = 0
        self.store_inventory_responses = 0
        self.store_inventory_rejection = None
        self.clothing_checkout = None
        self.clothing_purchase_successes = 0
        self.clothing_purchase_rejection = None
        self.attribute_quote_levels_match = None
        self.career_create_shape = None
        self.registration_attempts = 0
        self.registration_rejection = None
        if reward_ledger is not None:
            policy = reward_policy or Path(__file__).resolve().parents[1] / 'configs/career-rewards.json'
            self.reward_ledger = CareerRewardLedger(reward_ledger, game_reward_vc=load_reward_policy(policy))
        if attribute_purchase_limits is not None and (not attribute_prices or self.career_registration is None or
                                                      self.reward_ledger is None or attribute_purchase_probe):
            raise ValueError('purchases require prices, registry, ledger and exclude negative probe')
        self.attribute_checkout = (NativeAttributeCheckout(self.reward_ledger,self.career_registration,attribute_purchase_limits)
                                   if attribute_purchase_limits is not None else None)
        self.boost_checkout = None
        if boost_prices is not None:
            if self.attribute_checkout is None or not isinstance(self.career_registration, AutomaticCareerRegistration):
                raise ValueError('boost checkout requires the shared purchase route and an owner-scoped registry')
            self.boost_checkout = NativeBoostCheckout(self.reward_ledger, prices=boost_prices)
        self.badge_checkout = None
        if badge_update_contracts is not None or badge_contract_resolver is not None:
            if badge_update_probe or self.reward_ledger is None or self.career_registration is None:
                raise ValueError('badge confirmation requires registry and ledger; excludes negative probe')
            from server.mycareer.native_badge_checkout import NativeBadgeCheckout
            self.badge_checkout = NativeBadgeCheckout(self.reward_ledger,self.career_registration,badge_update_contracts or (),resolve_contract=badge_contract_resolver)
        if tattoo_store:
            import json
            if self.store_layout is None or store_layout_path is None:
                raise ValueError('tattoo browsing requires native tattoo layout')
            from server.stores.catalog import validate_tattoo_layout_binding
            validate_tattoo_layout_binding(store_catalog_path,store_layout_path)
        if type(tattoo_checkout) is not bool or (tattoo_checkout and not (tattoo_store and clothing_checkout)):
            raise ValueError('tattoo checkout requires tattoo browsing and checkout')
        if clothing_checkout:
            if self.store_catalog is None or self.reward_ledger is None or (store_career_id is None and self.career_registration is None):
                raise ValueError('clothing checkout requires catalog, ledger and verified career')
            from server.stores.native_checkout import NativeClothingCheckout
            self.clothing_checkout = NativeClothingCheckout(self.reward_ledger,self.store_catalog,
                None if self.career_registration is not None else store_career_id,
                verify_career=self.career_registration._registered_build if self.career_registration is not None else None,
                tattoo_checkout=tattoo_checkout,wheels_checkout=wheels_store)
        if name_validation and self.profile_store is None:
            raise ValueError('name validation experiment requires profile storage')
        self.profile_fixture = (ProfileSyncFixture(profile_bundle, session_update=session_update,
                                                  upload_probe=upload_probe, store=self.profile_store,
                                                  name_validation=name_validation, vc_probe=vc_probe,
                                                  upgrade_price_probe=upgrade_price_probe,
                                                  career_create_probe=career_create_probe,
                                                  career_registration=self.career_registration is not None,
                                                  attribute_prices=attribute_prices,
                                                  attribute_purchase_probe=attribute_purchase_probe,
                                                  attribute_purchase=self.attribute_checkout is not None,
                                                  neighborhood_probe=neighborhood_probe,
                                                  store_probe=store_probe,
                                                  badge_update_probe=badge_update_probe or self.badge_checkout is not None)
                                if profile_bundle is not None or self.profile_store is not None else None)
        self.badge_update_shape = None
        self.upload_commits = 0
        self.profile_counts = {path: 0 for path in self.profile_fixture.routes} if self.profile_fixture else {}
        self.upload_probe = upload_probe
        self.upload_attempts = 0
        self.upload_body_bytes = 0
        self.upload_format_hint = None
        self.upload_fieldlist_size = None
        self.profile_lock = threading.Lock()
        self.negative_login = negative_login
        self.missing_session_key = missing_session_key
        self.negative_account_data = negative_account_data
        self.minimal_account_data = minimal_account_data
        super().__init__(("127.0.0.1", port), ResearchHandler)


class ResearchHandler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, format, *args):
        # Request URLs and headers may contain private data; don't log them.
        pass

    def discard_rejected_body(self, remaining):
        # Only called after the global one-MiB framing limit has passed.
        # Closing with unread bytes can reset a Windows connection before its
        # 413 reaches the client. Drain bounded chunks without retaining them.
        # The response has already been sent: do not wait for a body that a
        # header-only client will never send. Bound the entire drain duration.
        import time
        deadline = time.monotonic() + 0.25
        try:
            while remaining and time.monotonic() < deadline:
                self.connection.settimeout(max(0.001, deadline - time.monotonic()))
                chunk = self.rfile.read(min(remaining, 8192))
                if not chunk:
                    break
                remaining -= len(chunk)
        except (TimeoutError, OSError):
            pass

    def respond(self, status, body, content_type, encoding=None, *, fieldlist_size=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        if fieldlist_size is not None:
            self.send_header("VCFIELDLIST_SIZE", str(fieldlist_size))
        self.send_header("X-Research-Only", "true")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        if encoding:
            self.send_header("Content-Encoding", encoding)
        self.end_headers()
        self.wfile.write(body)
        self.close_connection = True

    def do_GET(self):
        if self.path == "/health" and self.server.profile_fixture is not None:
            with self.server.profile_lock:
                counts = dict(self.server.profile_counts)
                upload_stats = ({"attempts": self.server.upload_attempts,
                                 "discarded_body_bytes": self.server.upload_body_bytes,
                                 "format_hint": self.server.upload_format_hint,
                                 "fieldlist_size": self.server.upload_fieldlist_size}
                                if self.server.upload_probe else None)
            body = json.dumps({"mode": "local-profile-store" if self.server.profile_store is not None else "local-profile-probe", "game_compatible": False,
                               "complete_online_support": False, "responses": counts,
                               'last_career_create_shape': self.server.career_create_shape,
                               'registration': {'attempts': self.server.registration_attempts,
                                                'last_rejection': self.server.registration_rejection},
                               'attribute_prices': {'enabled': self.server.attribute_prices,
                                                    'vc_per_point': VC_PER_POINT if self.server.attribute_prices else None,
                                                    'purchases_enabled': self.server.attribute_checkout is not None,
                                                    'purchase_success_responses': self.server.attribute_purchase_successes,
                                                    'last_purchase_rejection': self.server.attribute_purchase_rejection,
                                                    'last_quote_rejection': self.server.attribute_quote_rejection,
                                                    'last_quote_matches_stored_levels': self.server.attribute_quote_levels_match,
                                                    'last_purchase_shape': self.server.attribute_purchase_shape},
                             'neighborhood': {'implemented': False, 'last_search_shape': self.server.neighborhood_shape},
                             'stores': {'implemented': False, 'request_shapes': self.server.store_shapes,
                                        'catalog_items': self.server.store_catalog.item_count if self.server.store_catalog else 0,
                                        'catalog_responses': self.server.store_catalog_responses,
                                        'layout_pages': self.server.store_layout.page_count if self.server.store_layout else 0,
                                        'layout_responses': self.server.store_layout_responses,
                                        'checkout_shape': self.server.store_checkout_shape,
                                        'inventory_responses': self.server.store_inventory_responses,
                                        'inventory_rejection': self.server.store_inventory_rejection,
                                        'inventory_filter_shape': self.server.clothing_checkout.inventory_filter_shape if self.server.clothing_checkout else None,
                                        'purchase_successes': self.server.clothing_purchase_successes,
                                        'purchase_rejection': self.server.clothing_purchase_rejection,
                                        'purchases_enabled': self.server.clothing_checkout is not None},
                               **({"negative_upload_probe": upload_stats} if upload_stats is not None else {}),
                               **({"upload_commits": self.server.upload_commits, "single_profile": True}
                                  if self.server.profile_store is not None else {}),
                               **({'career_rewards': {'completed_nba_game_vc': self.server.reward_ledger.game_reward_vc,
                                                      'game_protocol_connected': False,
                                                      'vc_probe_enabled': self.server.vc_probe,
                                                      'last_earn_shape': self.server.vc_request_shape,
                                                      'last_upgrade_price_shape': self.server.upgrade_price_shape}}
                                  if self.server.reward_ledger is not None else {})}).encode()
            self.respond(200, body, "application/json")
        elif self.path == "/health":
            report = inspect_service_fixture(build_demo_fixture())
            body = json.dumps({"mode": "synthetic-research",
                               "game_compatible": False,
                               "demo_service_count": report["service_count"]}).encode()
            self.respond(200, body, "application/json")
        elif self.path == "/research/service-fixture":
            body = gzip.compress(build_demo_fixture(), mtime=0)
            self.respond(200, body, "application/octet-stream", "gzip")
        elif self.path == "/research/login-subset-fixture":
            body = gzip.compress(build_demo_login_fixture(), mtime=0)
            self.respond(200, body, "application/octet-stream", "gzip")
        else:
            self.respond(404, b'{"error":"unknown research route"}', "application/json")

    def do_POST(self):
        # The game can append a query string to the configured service URI.
        # Classify only the known path; never log query values.
        profile_path = self.path.partition("?")[0]
        profile_route = self.server.profile_fixture is not None and profile_path in self.server.profile_fixture.routes
        upload_route = profile_route and profile_path == "/research/userdata-upload"
        name_route = profile_route and profile_path == "/research/name-validation"
        vc_earn_route = profile_route and profile_path == '/research/vc-earn-probe'
        price_route = profile_route and profile_path == '/research/upgrade-price-probe'
        career_create_route = profile_route and profile_path == '/research/career-create-probe'
        registration_route = profile_route and profile_path == '/research/career-register'
        quote_route = profile_route and profile_path == '/research/attribute-prices'
        purchase_route = profile_route and profile_path == '/research/attribute-purchase'
        purchase_probe_route = profile_route and profile_path == '/research/attribute-purchase-probe'
        neighborhood_route = profile_route and profile_path == '/research/world-search-probe'
        store_probe_route = profile_route and profile_path in STORE_PROBE_ROUTES
        badge_probe_route = profile_route and profile_path == '/research/badge-update-probe'
        diagnostic_route = badge_probe_route or vc_earn_route or price_route or career_create_route or purchase_probe_route or neighborhood_route or store_probe_route
        if upload_route:
            with self.server.profile_lock:
                self.server.upload_attempts += 1
        store_upload = upload_route and self.server.profile_store is not None
        account = ((self.server.negative_account_data or self.server.minimal_account_data)
                   and self.path.partition("?")[0] == "/research/account-data")
        if profile_route or account or ((self.server.negative_login or self.server.missing_session_key)
                       and self.path == "/Session/login"):
            # Bound and discard the body; never interpret or retain credentials.
            lengths = self.headers.get_all("Content-Length", [])
            if self.headers.get("Transfer-Encoding") is not None or len(lengths) != 1:
                self.respond(400, b'{"error":"unsupported framing"}', "application/json")
                return
            length_text = lengths[0]
            if not length_text.isascii() or not length_text.isdecimal() or len(length_text) > 7:
                self.respond(400, b'{"error":"invalid length"}', "application/json")
                return
            remaining = int(length_text)
            if remaining > 1024 * 1024:
                self.respond(413, b'{"error":"body too large"}', "application/json")
                return
            admitted_length = remaining
            if name_route and remaining > 4096:
                self.respond(413, b'{"error":"name request too large"}', "application/json")
                self.discard_rejected_body(remaining)
                return
            if (diagnostic_route or registration_route or quote_route or purchase_route) and remaining > 65536:
                self.respond(413, b'{"error":"earn probe too large"}', 'application/json')
                self.discard_rejected_body(remaining)
                return
            prefix = b""
            upload_parts = [] if store_upload or name_route or diagnostic_route or registration_route or quote_route or purchase_route else None
            while remaining:
                chunk = self.rfile.read(min(remaining, 8192))
                if upload_route and len(prefix) < 4:
                    prefix += chunk[:4-len(prefix)]
                if store_upload or name_route or diagnostic_route or registration_route or quote_route or purchase_route:
                    upload_parts.append(chunk)
                consumed = len(chunk)
                if not consumed:
                    self.close_connection = True
                    return
                remaining -= consumed
            upload_committed = False
            if purchase_route:
                if self.server.store_catalog is not None:
                    try:
                        report = inspect_response_fixture(b''.join(upload_parts))
                        checkout_shape = {'parsed': True, 'record_count': len(report['records']),
                                          'fields': [{'field_id': record['field_id'], 'kind': record['kind']}
                                                     for record in report['records'][:128]]}
                    except ValueError:
                        checkout_shape = {'parsed': False}
                    with self.server.profile_lock:
                        self.server.store_checkout_shape = checkout_shape
                try:
                    request = b''.join(upload_parts)
                    boost_checkout = self.server.boost_checkout
                    if boost_checkout is not None and is_boost_checkout(request):
                        body = boost_checkout.response(
                            request, registration=self.server.career_registration,
                            request_ids=self.headers.get_all('VC-Request-ID', []),
                        )
                    else:
                        body = self.server.attribute_checkout.purchase(request)
                        with self.server.profile_lock:
                            self.server.attribute_purchase_successes += 1
                            self.server.attribute_purchase_rejection = None
                except ValueError as error:
                    # Native failure callback remains recoverable; no grant or
                    # debit occurs for rejected orders. Never log request values.
                    from tools.scripts.profile_sync_fixture import result_records,qword
                    labels={'checkout exceeds bound','invalid checkout framing','invalid checkout type',
                            'invalid checkout item count','unexpected checkout fields','invalid checkout multiplicity',
                            'only attribute checkout supported','invalid checkout price or levels',
                            'mixed career or duplicate attribute','checkout career is not verified',
                            'attribute is not registered or exceeds build cap','stale attribute transition','insufficient VC'}
                    with self.server.profile_lock:
                        self.server.attribute_purchase_rejection=str(error) if str(error) in labels else 'invalid checkout'
                    try:balance=self.server.reward_ledger.balance('local-research-player')
                    except (OSError,sqlite3.Error):
                        self.respond(503,b'{"error":"purchase storage unavailable"}','application/json')
                        return
                    body=gzip.compress(result_records(0x0BADC0DE)+qword(0x93B1E1E4,balance)+bytes(16),mtime=0)
                except (OSError,sqlite3.Error):
                    self.respond(503,b'{"error":"purchase storage unavailable"}','application/json')
                    return
                with self.server.profile_lock:
                    self.server.profile_counts[profile_path] += 1
                self.respond(200,body,'application/octet-stream',fieldlist_size=len(body))
                return
            if badge_probe_route:
                from server.mycareer.badge_updates import parse_badge_changes
                from tools.scripts.profile_sync_fixture import result_records
                try:
                    request = b''.join(upload_parts)
                    career_id, changes = parse_badge_changes(request)
                    self.server.career_registration._registered_build(career_id)
                    shape = {'parsed': True, 'change_count': len(changes)}
                    body = (self.server.badge_checkout.confirm(request) if self.server.badge_checkout is not None
                            else gzip.compress(result_records(0x0BADC0DE)+bytes(16),mtime=0))
                except ValueError:
                    shape = {'parsed': False}
                    body = gzip.compress(result_records(0x0BADC0DE)+bytes(16),mtime=0)
                except (OSError,sqlite3.Error):
                    self.respond(503,b'{"error":"badge storage unavailable"}','application/json')
                    return
                with self.server.profile_lock:
                    self.server.badge_update_shape = shape
                    self.server.profile_counts[profile_path] += 1
                self.respond(200,body,'application/octet-stream',fieldlist_size=len(body))
                return
            if quote_route:
                try:
                    body = attribute_price_response(b''.join(upload_parts), self.server.career_registration)
                    from tools.scripts.response_fixture import _unwrap
                    quote_raw, _ = _unwrap(b''.join(upload_parts))
                    quote_career = next(struct.unpack_from('>Q', quote_raw, offset+8)[0]
                                        for offset in range(0,len(quote_raw)-16,16)
                                        if struct.unpack_from('>I',quote_raw,offset)[0] == 0xD5E5F21D)
                    self.server.career_registration.complete_creation(quote_career)
                    if self.server.attribute_checkout is not None:
                        match=self.server.attribute_checkout.quote_levels_match(b''.join(upload_parts))
                        with self.server.profile_lock:self.server.attribute_quote_levels_match=match
                except ValueError as error:
                    labels = {'price request exceeds bound', 'unexpected price framing',
                              'unexpected price field', 'invalid price attributes',
                              'invalid price metadata', 'unknown quote career',
                              'invalid registered build', 'invalid price attribute or level'}
                    with self.server.profile_lock:
                        self.server.attribute_quote_rejection = (str(error) if str(error) in labels
                                                                 else 'invalid quote framing')
                    self.respond(400, b'{"error":"invalid attribute quote request"}', 'application/json')
                    return
                except (OSError, sqlite3.Error):
                    self.respond(503, b'{"error":"quote storage unavailable"}', 'application/json')
                    return
                with self.server.profile_lock:
                    self.server.attribute_quote_rejection = None
                    self.server.profile_counts[profile_path] += 1
                self.respond(200, body, 'application/octet-stream', fieldlist_size=len(body))
                return
            if diagnostic_route:
                # Retain shape only: never names, values, identifiers, tokens,
                # request headers/query strings or raw earn bodies.
                try:
                    report = inspect_response_fixture(b''.join(upload_parts),
                                                      allow_unterminated_wide=store_probe_route)
                    shape = {'parsed': True, 'fields': [
                        {'field_id': r['field_id'], 'kind': r['kind']}
                        for r in report['records'][:128]],
                        'record_count': len(report['records'])}
                except ValueError as error:
                    shape = {'parsed': False}
                    if store_probe_route:
                        # Fixed categories only; exception messages can contain
                        # request content in future decoders, so never return them.
                        reasons = {
                            'payload reference outside buffer': 'reference-offset',
                            'payload reference exceeds buffer': 'reference-length',
                            'wide string byte length must be even': 'wide-string-length',
                            'wide string lacks bounded terminator': 'wide-string-terminator',
                            'narrow string lacks bounded terminator': 'narrow-string-terminator',
                            'missing or truncated record-table terminator': 'table-terminator',
                            'noncanonical zero-identifier terminator': 'table-terminator',
                            'unreferenced payload unsupported for inline-only fixture': 'unexpected-payload',
                        }
                        message = str(error)
                        shape['failure_reason'] = ('field-type' if message.startswith('unsupported marker at offset ')
                                                   else reasons.get(message, 'framing-or-compression'))
                with self.server.profile_lock:
                    if store_probe_route:
                        self.server.store_shapes[profile_path] = shape
                    elif neighborhood_route:
                        self.server.neighborhood_shape = shape
                    elif purchase_probe_route:
                        self.server.attribute_purchase_shape = shape
                    elif career_create_route:
                        self.server.career_create_shape = shape
                    elif price_route:
                        self.server.upgrade_price_shape = shape
                    else:
                        self.server.vc_request_shape = shape
            if profile_path == '/research/clothing-checkout' and self.server.clothing_checkout is not None:
                try:
                    body = self.server.clothing_checkout.purchase(b''.join(upload_parts))
                    with self.server.profile_lock:
                        self.server.clothing_purchase_successes += 1
                        self.server.clothing_purchase_rejection = None
                except ValueError as error:
                    from tools.scripts.profile_sync_fixture import result_records,qword
                    labels = {'clothing request exceeds bound', 'unexpected clothing checkout fields',
                              'clothing career mismatch', 'invalid clothing cart blob', 'invalid compressed clothing cart',
                              'invalid clothing cart JSON', 'invalid clothing cart count', 'unsupported clothing cart item',
                              'unknown or duplicate clothing item', 'unsupported clothing type', 'invalid clothing quantity',
                              'clothing price mismatch', 'insufficient VC'}
                    with self.server.profile_lock:
                        self.server.clothing_purchase_rejection = str(error) if str(error) in labels else 'clothing request rejected'
                    try:
                        balance = self.server.reward_ledger.balance('local-research-player')
                    except (OSError,sqlite3.Error):
                        self.respond(503,b'{"error":"clothing storage unavailable"}','application/json')
                        return
                    body = gzip.compress(result_records(0x0BADC0DE)+qword(0x93B1E1E4,balance)+bytes(16),mtime=0)
                except (OSError,sqlite3.Error):
                    self.respond(503,b'{"error":"clothing storage unavailable"}','application/json')
                    return
                with self.server.profile_lock:
                    self.server.profile_counts[profile_path] += 1
                self.respond(200,body,'application/octet-stream',fieldlist_size=len(body))
                return
            store_response = (self.server.store_catalog.response if profile_path == '/research/store-catalog-probe' and self.server.store_catalog is not None
                              else self.server.store_layout.response if profile_path == '/research/store-layout-probe' and self.server.store_layout is not None
                              else self.server.clothing_checkout.owned_response if profile_path == '/research/store-inventory-probe' and self.server.clothing_checkout is not None else None)
            if store_response is not None:
                try:
                    body = store_response(b''.join(upload_parts))
                except ValueError as error:
                    # Unsupported pages or shapes retain the negative fixture.
                    # Catalog response never changes ownership, VC or profiles.
                    if profile_path == '/research/store-inventory-probe':
                        labels = {'inventory request exceeds bound','invalid inventory request',
                                  'invalid inventory request fields','invalid inventory check flag',
                                  'inventory career mismatch','invalid inventory filter','unsupported inventory filter'}
                        with self.server.profile_lock:
                            self.server.store_inventory_rejection = str(error) if str(error) in labels else 'inventory framing rejected'
                    pass
                except (OSError,sqlite3.Error):
                    self.respond(503,b'{"error":"store content unavailable"}','application/json')
                    return
                else:
                    with self.server.profile_lock:
                        if profile_path == '/research/store-layout-probe':
                            self.server.store_layout_responses += 1
                        elif profile_path == '/research/store-inventory-probe':
                            self.server.store_inventory_responses += 1
                            self.server.store_inventory_rejection = None
                        else:
                            self.server.store_catalog_responses += 1
                        self.server.profile_counts[profile_path] += 1
                    self.respond(200, body, 'application/octet-stream', fieldlist_size=len(body))
                    return
            if registration_route:
                with self.server.profile_lock:
                    self.server.registration_attempts += 1
                try:
                    body = self.server.career_registration.register(b''.join(upload_parts))
                except ValueError as error:
                    # Only fixed adapter validation labels, never request values.
                    labels = {'unexpected registration framing', 'unexpected registration field',
                              'noncanonical identifier', 'unexpected field multiplicity',
                              'attribute names must be distinct',
                              'only unregistered builds supported; import is separate',
                              'unknown registered career identity',
                              'registered career identity does not match operation',
                              'operation already belongs to another build'}
                    with self.server.profile_lock:
                        self.server.registration_rejection = str(error) if str(error) in labels else 'invalid registration'
                    self.respond(400, b'{"error":"registration rejected"}', 'application/json')
                    return
                except (OSError, sqlite3.Error):
                    self.respond(503, b'{"error":"registration storage unavailable"}', 'application/json')
                    return
                with self.server.profile_lock:
                    self.server.registration_rejection = None
                    self.server.profile_counts[profile_path] += 1
                self.respond(200, body, 'application/octet-stream', fieldlist_size=len(body))
                return
            if name_route:
                try:
                    body = name_validation_response(b''.join(upload_parts))
                except ValueError:
                    self.respond(400, b'{"error":"invalid name request"}', 'application/json')
                    return
                with self.server.profile_lock:
                    self.server.profile_counts[profile_path] += 1
                self.respond(200, body, 'application/octet-stream', fieldlist_size=len(body))
                return
            if store_upload:
                boundaries = self.headers.get_all("VCFIELDLIST_SIZE", [])
                value = boundaries[0] if len(boundaries) == 1 else ""
                if (not value.isascii() or not value.isdecimal() or len(value) > 7
                        or not 0 < int(value) < admitted_length):
                    self.respond(400, b'{"error":"invalid upload boundary"}', "application/json")
                    return
                request = b"".join(upload_parts)
                payload = request[int(value):]
                if self.server.appearance_uploads is not None and not payload.startswith(b'BNH"'):
                    try:
                        body = self.server.appearance_uploads.put(request[:int(value)], payload)
                    except ValueError:
                        self.respond(400, b'{"error":"appearance upload rejected"}', 'application/json')
                        return
                    except OSError:
                        self.respond(503, b'{"error":"appearance storage unavailable"}', 'application/json')
                        return
                    with self.server.profile_lock:
                        self.server.profile_counts[profile_path] += 1
                    self.respond(200, body, 'application/octet-stream', fieldlist_size=len(body))
                    return
                try:
                    self.server.profile_store.put(payload)
                except ValueError:
                    self.respond(400, b'{"error":"invalid online profile bundle"}', "application/json")
                    return
                except OSError:
                    self.respond(503, b'{"error":"profile storage failed"}', "application/json")
                    return
                upload_committed = True
            if profile_route:
                with self.server.profile_lock:
                    self.server.profile_counts[profile_path] += 1
                    if upload_committed:
                        self.server.upload_commits += 1
                    if upload_route:
                        self.server.upload_body_bytes += admitted_length
                        # Retain only a format label, never payload bytes or header text.
                        self.server.upload_format_hint = (
                            "decoded-bundle" if prefix == b'BNH"' else
                            "encrypted-bundle" if prefix == b'EBNH' else
                            "gzip-prefix" if prefix[:2] == b'\x1f\x8b' else "unknown")
                        boundaries = self.headers.get_all("VCFIELDLIST_SIZE", [])
                        value = boundaries[0] if len(boundaries) == 1 else ""
                        self.server.upload_fieldlist_size = (
                            int(value) if value.isascii() and value.isdecimal()
                            and len(value) <= 7 and int(value) <= admitted_length else None)
                try:
                    boundary, body = self.server.profile_fixture.response(
                        profile_path, self.server.server_port, upload_committed=upload_committed,
                        vc_balance=self.server.reward_ledger.balance('local-research-player')
                        if profile_path.startswith('/research/vc-') else 0)
                except LookupError:
                    self.respond(404, b'{"error":"no stored profile"}', "application/json")
                    return
                except (OSError, ValueError):
                    self.respond(503, b'{"error":"profile storage unavailable"}', "application/json")
                    return
                self.respond(200, body, "application/octet-stream", fieldlist_size=boundary)
                return
            # The second probe passes RESULT but intentionally omits SESSION_KEY.
            # It reaches the observed missing-key failure, not session completion.
            result = (0x504521A8 if (self.server.missing_session_key and not account)
                      or (self.server.minimal_account_data and account) else 0x0BADC0DE)
            raw = struct.pack(">IIII", 0xE3920695, 0x1423ADD2, result, 0) + bytes(16)
            body = gzip.compress(raw, mtime=0)
            # Gzip is the binary protocol envelope, not HTTP Content-Encoding.
            self.respond(200, body, "application/octet-stream", fieldlist_size=len(body))
            return
        # Don't consume, retain, or echo game login bodies or credentials.
        self.respond(501, b'{"error":"game protocol not implemented"}', "application/json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=20218)
    probes = parser.add_mutually_exclusive_group()
    probes.add_argument("--negative-login", action="store_true",
                        help="Return a deliberate binary login failure for local research")
    probes.add_argument("--missing-session-key", action="store_true",
                        help="Pass RESULT but deliberately fail the session-key check")
    probes.add_argument("--negative-account-data", action="store_true",
                        help="Return a deliberate failure for the local account-data route")
    probes.add_argument("--minimal-account-data", action="store_true",
                        help="Experimental RESULT-only account success; no profile or career data")
    probes.add_argument("--profile-bundle", type=Path,
                        help="Opt-in local profile fixture from a private decoded bundle; not complete online support")
    probes.add_argument("--profile-store", type=Path,
                        help="Opt-in single-profile loopback storage directory; no account authorization")
    parser.add_argument("--session-update", action="store_true",
                        help="Experimental minimal renewal response; requires --profile-bundle")
    parser.add_argument("--upload-probe", action="store_true",
                        help="Empty enumeration and deliberate upload failure; discards bodies, no storage")
    parser.add_argument('--name-validation', action='store_true',
                        help='Experimental local name syntax validation; requires --profile-store')
    parser.add_argument('--reward-ledger', type=Path,
                        help='Opt-in private VC ledger; game completion protocol not connected yet')
    parser.add_argument('--reward-policy', type=Path,
                        help='Reward configuration; requires --reward-ledger')
    parser.add_argument('--vc-probe', action='store_true',
                        help='Native balance/negative earn transport probe; never awards VC')
    parser.add_argument('--upgrade-price-probe', action='store_true',
                        help='Negative attribute-price transport probe; no quotes or purchases')
    parser.add_argument('--neighborhood-probe', action='store_true',
                        help='Negative WORLD:SEARCH discovery probe; no world hosting')
    parser.add_argument('--store-probe', action='store_true',
                        help='Negative catalog/inventory request probe; no store purchases')
    parser.add_argument('--store-catalog', type=Path,
                        help='Private native fallback catalog for read-only Swags compatibility test')
    parser.add_argument('--store-layout', type=Path,
                        help='Private native Swags directory layout; requires --store-catalog')
    parser.add_argument('--clothing-checkout',action='store_true',
                        help='Opt-in permanent clothing purchase/owned-item compatibility test')
    parser.add_argument('--store-career-id',type=int,
                        help='Operator-verified career ID for clothing checkout; never packet-derived')
    parser.add_argument('--attribute-prices', action='store_true',
                        help='Experimental 100 VC per point attribute quotes; no purchases')
    parser.add_argument('--attribute-purchase-probe', action='store_true',
                        help='Negative checkout transport probe; no debit or upgrade success')
    parser.add_argument('--attribute-purchase-limits',type=Path,action='append',
                        help='Opt-in purchases for one career with operator-verified native limits')
    parser.add_argument('--career-create-probe', action='store_true',
                        help='Negative career registration probe; shape only, no IDs or save success')
    parser.add_argument('--career-registration-db', type=Path,
                        help='Controlled single-operation build registry; requires profile storage')
    parser.add_argument('--career-registration-operation',
                        help='Unique operator-issued operation for one intentionally new test save')
    parser.add_argument('--shoe-store', action='store_true',
                        help='Serve the native shoe-store page from explicitly tagged catalog items')
    args = parser.parse_args()
    if args.shoe_store and args.store_catalog is None:
        parser.error('--shoe-store requires --store-catalog')
    if args.store_probe and args.profile_store is None:
        parser.error('--store-probe requires --profile-store')
    if args.store_catalog is not None and (not args.store_probe or args.profile_store is None):
        parser.error('--store-catalog requires --store-probe and --profile-store')
    if args.store_layout is not None and args.store_catalog is None:
        parser.error('--store-layout requires --store-catalog')
    if args.clothing_checkout and (args.store_catalog is None or args.reward_ledger is None or args.store_career_id is None):
        parser.error('--clothing-checkout requires --store-catalog, --reward-ledger and --store-career-id')
    if args.neighborhood_probe and args.profile_store is None:
        parser.error('--neighborhood-probe requires --profile-store')
    if args.name_validation and args.profile_store is None:
        parser.error('--name-validation requires --profile-store')
    if args.reward_ledger is not None and args.profile_store is None:
        parser.error('--reward-ledger requires --profile-store')
    if args.reward_policy is not None and args.reward_ledger is None:
        parser.error('--reward-policy requires --reward-ledger')
    if args.vc_probe and args.reward_ledger is None:
        parser.error('--vc-probe requires --reward-ledger')
    if args.upgrade_price_probe and not args.vc_probe:
        parser.error('--upgrade-price-probe requires --vc-probe')
    if args.attribute_prices and (args.career_registration_db is None or not args.vc_probe):
        parser.error('--attribute-prices requires career registration and --vc-probe')
    if args.attribute_purchase_probe and not args.attribute_prices:
        parser.error('--attribute-purchase-probe requires --attribute-prices')
    if args.attribute_purchase_limits is not None and (not args.attribute_prices or args.attribute_purchase_probe):
        parser.error('--attribute-purchase-limits requires prices and excludes negative probe')
    if args.career_create_probe and args.profile_store is None:
        parser.error('--career-create-probe requires --profile-store')
    if (args.career_registration_db is None) != (args.career_registration_operation is None):
        parser.error('registration database and operation must be supplied together')
    if args.career_registration_db is not None and (args.profile_store is None or args.career_create_probe):
        parser.error('registration requires profile storage and excludes --career-create-probe')
    if args.upload_probe and args.profile_bundle is None:
        parser.error("--upload-probe requires --profile-bundle")
    if args.session_update and args.profile_bundle is None and args.profile_store is None:
        parser.error("--session-update requires --profile-bundle or --profile-store")
    profile_bundle = None
    if args.profile_bundle is not None:
        try:
            with args.profile_bundle.open("rb") as incoming:
                profile_bundle = incoming.read(MAX_BYTES + 1)
            ProfileSyncFixture(profile_bundle)
        except (OSError, ValueError) as error:
            parser.error(f"invalid private profile bundle: {type(error).__name__}")
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    with ResearchServer(args.port, negative_login=args.negative_login,
                        missing_session_key=args.missing_session_key,
                        negative_account_data=args.negative_account_data,
                        minimal_account_data=args.minimal_account_data,
                        profile_bundle=profile_bundle, session_update=args.session_update, upload_probe=args.upload_probe,
                        profile_store=args.profile_store, name_validation=args.name_validation,
                        reward_ledger=args.reward_ledger, reward_policy=args.reward_policy,
                        vc_probe=args.vc_probe, upgrade_price_probe=args.upgrade_price_probe,
                        career_create_probe=args.career_create_probe,
                        career_registration_db=args.career_registration_db,
                        career_registration_operation=args.career_registration_operation,
                        attribute_prices=args.attribute_prices,
                        attribute_purchase_probe=args.attribute_purchase_probe,
                        attribute_purchase_limits=args.attribute_purchase_limits,
                        neighborhood_probe=args.neighborhood_probe,
                        store_probe=args.store_probe,
                        store_catalog_path=args.store_catalog,
                        store_layout_path=args.store_layout,
                        clothing_checkout=args.clothing_checkout,
                        store_career_id=args.store_career_id,
                        shoe_store=args.shoe_store) as server:
        print(f"Research fixture server: http://127.0.0.1:{server.server_port}", flush=True)
        print("Synthetic fixtures only; MyCAREER/MyPARK are not implemented.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
