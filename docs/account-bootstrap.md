# Account-data bootstrap gate — October 23, 2026

Current status: the minimal account response was accepted (state 2), but MyCAREER
still rejects entry after a profile-sync warning. Later dated sections supersede
the historical prepared-test notes below. No playable MyCAREER is verified.
RVAs apply only to the build recorded in static-analysis.md.

## Application connection checks

Routine 1649D60 calls 11516A0 on global object 59E8EB0. That helper requires
object+4=3 and object+24=0. The live snapshot passed those conditions. This
corrects the initial hypothesis that this first controller was blocking progress.
The same routine has feature-dependent branches and, when its argument is zero,
requires DD3520 to return 2. These checks are code-derived; a direct MyCAREER
callsite for this routine has not yet been established.

DD3520 returns member+58 of the object at global 59050E8. The live value was 0.
Its constructor initializes state 0, builds a service request wrapper at +78,
and registers the object for updates. Its update target E4C310 checks the primary
platform-user object (getter 1EF1EB0, member+80) and, when eligible with account
state 0 and no stored request result, invokes DCCC90.

## Concrete service request

DCCC90 has the exact diagnostic name
`VCNETMARE::USER_ACCOUNT::REQUEST::GetAccountData`. At DCCD3D it supplies request
ID 010A933A, then calls the service manager's virtual dispatcher at DCCD51.
A missing-service result 4221AF76 has a dedicated branch at DCCD55 that resets
retry timing/counters and returns without a network request. The active service
catalog was already observed empty; the ID is therefore a concrete missing entry.
This is not proof of the complete application's first request ordering.

A second account operation at E4C54D uses ID 733AAFD7. Its full semantics and
whether it is needed for initial connection are not established; do not implement
it as an alias of GetAccountData.

## Completion and identity checks

E4B590 processes the wrapper result after completion. It retrieves qword field
01CAAEE8 from the decoded response (or existing account data) and compares it with
the platform-user object's first qword at E4B616. A mismatch returns through the
account-reset/error path. Do not invent a user identifier or publish an account
value to satisfy this comparison. Actual identity-source and response requirements
remain to be validated locally without logging credentials or request payloads.

On the matching path, RESULT=504521A8 maps to state 2 at E4B6D3, followed by the
state setter E321F0. Other result codes map to other states. SUCCESS alone is not
an adequate account response; this path also checks identity and copies fields.
No account success response has been constructed or sent.

## Prepared local test

`build_account_service_fixture()` in tools/scripts/service_fixture.py emits one
five-field service entry with the code-derived ID 010A933A, invented local URI
`http://127.0.0.1:20218/research/account-data`, POST and binary format B6C95773.
The remaining selector is zero as in the earlier synthetic fixtures; its meaning
is unresolved. The fixture validates with the existing shape inspector, and a
new test independently checks the numeric ID, URI bytes and format. All 30 tests
pass. These tests do not establish that the game installed or requested the entry.

An ignored build-specific probe is prepared to nest this entry in the session
response while routing the known cache root to the project working copy. It will
return a deliberate failure to account-data requests, drain but never log their
bodies, and record only route classification/status/byte count. Game restart is
needed to run a fresh session test; the user was asked to exit normally. The
preserved backup and its limitations are documented in host-session-test.md.

## Sync-manifest callback (separate lead)

The session's application-callback list contains one observed callback, vtable
2665E20, method B3E350. It looks up qword field 93F13B2D and blob DD831C7A;
missing fields skip its manifest-update branch. Referenced names include
SYNCSERVICE, MANIFEST::MANIFEST and manifest_{0:x16}.bin. The earlier two-field
login omitted them. This is a separate potential prerequisite; its necessity for
online status and its payload grammar remain unverified.

## Live installation and request confirmed

A fresh-game login response nested the one-entry account service collection in
field B5017D25. The gzip response was 163 bytes and supplied matching
Content-Length/VCFIELDLIST_SIZE headers. The session error became zero and the
fixed synthetic session value was installed. Runtime catalog inspection then
confirmed service_count=1 and account_entry_present=true for 010A933A. The
career enumerate/download entries remain absent. Temporary URL and PLS-root
pointers were restored and verified after the exchange.

The first observation window ended before an account request. A later loopback
listener recorded a POST that did not match the exact path. The reviewed client
URI formatter can append a query string; the next listener matched the path
before '?' without printing or interpreting query values. It then recorded
account_route=true for a POST and sent HTTP 200 with the deliberate negative
binary RESULT 0BADC0DE. This confirms game-side catalog installation and request
routing to the invented local URI, not a valid account response.

The account state remained 0. A separate sampler looking for the account decoded
RESULT did not yet yield a result; its embedded-collection offset is unverified.
Do not equate sending the negative fixture with observing its decoded client code.
Retry metadata showed counts 8 then 9, with delays 80 then 90 seconds. This is a
snapshot consistent with the reviewed backoff code, not a general timing promise.
The library state matched CRC32(CONNECTED)=5E75065A. Inspection confirms that this
value allows the reviewed updater branch; the account state is a distinct gate.

Added `--negative-account-data` to the tracked research server for this path,
including optional query strings. It drains bounded bodies without logging them,
returns the deliberate negative binary envelope, and refuses unrelated POST paths.
The flag is mutually exclusive with the other failure probes. All 31 tests pass,
including exact failure bytes, length header, query matching and nonreflection.
No complete account response, MyPLAYER load, or playable MyCAREER is verified.
Next: validate the account response's identity field and its other consumed fields
before attempting the account-state transition to 2.

## Minimal account-success response (experimental)

Follow-up code inspection resolves the identity fallback: E4B5DF first looks for
01CAAEE8 in the reply at wrapper+38. If absent, E4B5FF switches to the existing
account collection at owner+30. Before dispatch, DCCDE7 calls E13F80 on that
collection. E13F80 copies the supplied collection, then writes the current
platform user's qword into 01CAAEE8 and its local strings into 8CB84FE9 and
B28711B9. It reads other optional input fields conditionally. Thus a RESULT-only
SUCCESS reply is a minimal candidate that uses the client's existing identity;
no account identifier or name needs to be read by our server.

Added explicit --minimal-account-data mode to the loopback research server.
Only the known account path receives a gzip RESULT=SUCCESS record plus terminator;
no session key, identity, names, profile or career content is supplied. Login and
other POST paths remain refused. All four probe modes are mutually exclusive.
The default remains unchanged. Integration tests assert exact response membership,
query handling, length headers, no credential reflection and login refusal.
All 32 tests pass; the live account-state result is recorded separately below.

The account request subclass stores its decoded reply at wrapper+38, confirmed
by ResultCallback E1DA20 (copies at E1DA4A). The previous sampler assumed +40 by
analogy with a different security-session request subclass; that offset was wrong.
Its empty observation must not be used to infer parser failure. The corrected
read-only sampler inspects only RESULT in the account reply at owner+B0 and can
observe the persisted result without reading identity or other values.

## First minimal-reply observation window

A bounded listener with --minimal-account-data was run while temporarily routing
only the known PLS physical root to the project working copy. It observed the
account state at 0 and a persisted decoded RESULT of 95B37D16. During this
300-second window no account POST reached the listener. A separate health GET
returned 200; the observer correctly classified it as not an account request.
The known cache-root pointer was restored and verified when the window ended.
No live acceptance or rejection of the new response has been demonstrated yet.

Read-only equality checks confirmed the installed service URI and POST method
still match the intended synthetic values. The result mapper at 1D8FAF0, through
its upper jump tables at 1D90164/1D900A8, maps Windows error 12029 to 95B37D16.
Microsoft documents 12029 as ERROR_WINHTTP_CANNOT_CONNECT:
https://learn.microsoft.com/en-us/windows/win32/winhttp/error-messages
This identifies a connection failure, not an account-schema rejection. Its
specific cause remains unresolved. Do not attribute it to a stale connection
cache without evidence.

A fresh-game experiment is prepared to keep one listener available through both
the login/catalog exchange and the subsequent account retry. It will send the
same RESULT-only account success candidate and observe state independently. The
user was asked to exit normally before this retry. Default server behavior still
refuses login; full login routing remains an ignored build-specific experiment.

## Live minimal account success — October 23, 2026

A fresh combined session/catalog probe reached downstream POSTs, but its older
exact-path classifier returned HTTP 501 for requests with appended query data.
That observation does not test the account response. Both temporary URL and PLS
root pointers were restored and verified. The ignored combined harness now
classifies both session and account routes by the path before the query.

A subsequent bounded listener using the tracked minimal-account-data mode
received a real game account POST and returned the 35-byte gzip RESULT-only
success envelope. The corrected observer recorded RESULT=504521A8 and account
state changing from 0 to 2. Final account state was 2; the temporary PLS root
pointer was restored and verified. No synthetic monitoring request was used to
produce this result. All 32 repository tests pass.

This confirms acceptance of the minimal reply and the account-state condition
used by the reviewed MyCAREER gate. It does not establish that the complete gate
passes at the next UI action, that a career can be created or loaded, or that
MyPARK works. Next: try MyCAREER once and record the screen and any next service
requirement. The executable remains unmodified; PLS routing is partial isolation
and does not protect already-open handles or other file providers.

## MyCAREER UI remains blocked after account success — October 23, 2026

User screenshots confirm Connect presented terms, followed by "Unable to
synchronize your user profile information." After dismissing that message,
MyCAREER displayed "You must be online to enter MyCAREER."

Read-only checks in the same running process after those screens still show
account state 2, controller state 3/status 0, library CONNECTED (5E75065A), and
platform-user state 1. Mode selector at 65922CC is 0, which takes the reviewed
1649D60 helper's default branch. These sampled conditions would satisfy that
helper. Therefore it is insufficient to identify the actual MyCAREER UI gate:
another check, call path or timing condition remains untraced. Account success
must not be described as proof that MyCAREER's complete online check passes.

Next investigation is the profile synchronization failure and the actual UI
rejection call path. Do not assume that returning generic SUCCESS for unrelated
services will provide a usable profile. No additional runtime writes were made
for these checks, and the screenshots do not establish the failing service ID.

## User-data sync enumeration lead — October 23, 2026

Read-only inspection identified USERDATASYNC_FRONTEND::SetLastSyncError at
25AEB0, storing result/detail at frontend+2C/+30. The frontend instance at
2E097A0 currently contains E16F9883 / 29F1736B. ENUMERATE_REQUEST::Function
257210 sets E16F9883 at 2572DA when content-enumeration starter 1636A00 returns
false. This matches a concrete failure path, but is not a synchronized call trace.

1636A00 requests service 8C8B8BF4 through the manager virtual slot +68 at
1636A4E and returns false if lookup does not yield SUCCESS. If lookup succeeds,
it builds parameters and starts the request via 1F085B0; that step can also fail.
A bounded runtime service-list check confirms 8C8B8BF4 is absent: the installed
catalog still contains only account service 010A933A. Thus missing enumeration
routing is confirmed; the precise historical failure branch remains inferred.

The enumeration callback 257D40 reads qword field BCA73CB1 and rejects a zero
value with D35EB7A9. It also reads qwords 38144069 and CAB9AB81 and copies them
into its local result collection. Their complete semantics and the response
schema remain unresolved. A result-only or empty-list SUCCESS is not supported
by this evidence; do not invent profile data or overwrite local saves.

Added build_account_sync_routing_fixture(): the account entry plus 8C8B8BF4 at
invented loopback URI /research/userdata-enumerate. It changes no default server
behavior and implements no successful sync response. Independent tests check the
two numeric IDs and URI payload references; all 33 tests pass. A private bounded
routing harness is prepared to return a deliberate failure for enumeration and
verify dispatch after a fresh session. Its URL/cache restoration guards remain.
It has not been run. Normal game exit is needed before installing the fresh test
catalog. The earlier 1649D60 lead belongs to OnlineStatService; a direct MyCAREER
UI rejection callsite remains unestablished.

## Enumeration routing exercised — October 23, 2026

Fresh game accepted the 199-byte gzip session/catalog response. It then sent the
account POST and two POSTs to /research/userdata-enumerate automatically during
startup. Account received RESULT=SUCCESS; enumeration received deliberate
0BADC0DE failure envelopes (35 gzip bytes each). A subsequent bounded catalog
inspection confirms both services installed, count 2. Final account state was 2,
security-session error 0, pending request absent, and synthetic session installed.
Both temporary URL/cache root pointers were restored and verified before this
checkpoint. This proves downstream enumeration dispatch, not profile sync success.

The user reported the profile synchronization warning immediately at boot and
provided its screenshot. A later read-only frontend snapshot reports result
31561019/detail E7452199, replacing the earlier E16F9883/29F1736B. These later
codes have not been mapped to a precise branch; no parser-acceptance claim is
made merely from HTTP 200 or the displayed warning. No manual Connect is needed
for this test; the previously sent prompt was superseded by automatic traffic.

Next: trace the enumeration completion and the meaning/requirements of BCA73CB1,
38144069 and CAB9AB81 before constructing a success candidate. Runtime getter
1CED400 validates internal type 6 and calls 1CEA9C0; value-zero handling in the
callback must be distinguished from missing-field/type errors. No further
profile payload, save update or runtime write was attempted at this checkpoint.

## Transfer dependencies and later error mapped — October 23, 2026

Read-only inspection of the still-open process confirms account state 2. Getter
1CED400 checks internal type 6 and calls indexed qword accessor 1CEA9C0. The
accessor returns the numeric element, or zero for an invalid index. Therefore
257D40's BCA73CB1 test is a nonzero numeric-value check, not just pointer presence.
The field's semantic name remains unresolved; it must not be set to an invented
identifier solely to advance the client.

The later frontend result 31561019 is also emitted by upload-start paths:
UPLOAD_REQUEST::PerformUpload 257A20 calls 1637580 at 257AF7; false produces
31561019 at 257B4A/257B51. Blocking frontend upload code has another instance at
25B6F7. SetLastSyncError is called with detail E7452199 from completion 25B030.
This supports an upload-start failure lead; it does not prove the exact callsite
that produced the historical snapshot, nor mean the enumeration failure reply
was parsed successfully. The prior warning attribution remains a hypothesis.

| Sync operation | Service ID | Lookup call | Evidence |
| --- | --- | --- | --- |
| Enumerate | 8C8B8BF4 | 1636A4E | Routed POST observed |
| Download | CA7A1109 | 163673F | Code-derived; not installed or exercised |
| Upload | 8290B650 | 163763C | Code-derived; not installed or exercised |

1637580 checks a supplied data pointer, account state 2 and primary platform user
before looking up upload service 8290B650. These prerequisites can also fail;
missing routing is not the only possible explanation for a false return. Current
two-entry catalog contains neither download nor upload. No upload/download route
was added, no body inspected, and no process write performed during this pass.

Next work: trace generic enumeration completion and distinguish its collection
framing from the per-entry callback before choosing a response. Before enabling
actual transfers, establish isolated destinations and preserve local save data;
existing PLS pointer routing does not isolate already-open file handles.

## Enumeration response count and completion handoff — October 23, 2026

Additional read-only code resolves BCA73CB1 as a count used by enumeration
consumers: 16362D0 retrieves it at 1636310, casts its low dword to a signed loop
bound and loops over indexed fields (01CAAEE8, CAB9AB81, 5B1C9F30, D51DC516,
38144069 and others). This is evidence of count semantics, rather than a profile
identifier. The userdata-specific callback 257D40 requires the numeric count to
be nonzero; its empty/missing count path returns D35EB7A9. Thus the proposed
empty-list shortcut does not pass that specific reader. Other enumeration
consumers can handle zero; do not generalize its rejection to every endpoint.

The generic request Stop routine 1F078A0 prepares decoded RESULT and invokes its
completion object's virtual +70 at 1F081A9 with the decoded collection as r9.
Callback wrapper 1F084D0 checks its function pointer at +38, extracts RESULT via
1CED060, and calls that function at 1F0852F with collection/result/context.
1F085B0 installs the function/context at request+190/+198 and supplies the
embedded wrapper at +158, aligning those offsets. The reviewed wrapper does not
itself iterate an array or skip a callback for zero records. These code paths
explain why HTTP success alone cannot demonstrate valid profile enumeration.

For the userdata-specific callback, count > 0 proceeds to copy first qword
38144069 into local field 6E51AFBB and first qword CAB9AB81 into B772F832, then
stores the supplied RESULT. This does not validate an entire usable profile or
establish the meaning of those two metadata values. No successful response was
sent in this pass. A next implementation needs coherent metadata and transfer
content, rather than only an invented positive count. Existing upload/download
routes remain absent; the current live account state was not changed.
