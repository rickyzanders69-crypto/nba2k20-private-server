# Account-data bootstrap gate — October 23, 2026

Status: read-only code and bounded runtime metadata, plus an offline service
fixture. No account-data exchange or connected MyCAREER session has been verified.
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
