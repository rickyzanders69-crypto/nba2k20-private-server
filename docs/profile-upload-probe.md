# Negative profile-upload transport probe

This is an explicit failure experiment, not a profile store or a MyCAREER fix.
Default server/profile behavior is unchanged. With a private validated bundle:

```powershell
python -m server.research_server --profile-bundle captures/profile-candidates/userdata-online-candidate.local.bin --session-update --upload-probe
```

The bundle is validated as in the existing profile mode, but this probe never
serves it. Login advertises account, enumeration and upload, omitting download.
Upload service ID 8290B650 is confirmed at native lookup 163763C. Enumeration
returns count 0 without invented size/ID metadata. The userdata callback at
257D40 rejects zero count with D35EB7A9; this is intentional. It does not mean
an empty enumeration is a completed sync. Whether a later client branch tries
upload must be measured; the probe does not force or invoke native operations.

If upload is reached, its bounded body is consumed and discarded. Only attempt
count, consumed length, a format label and a valid numeric VCFIELDLIST_SIZE are
reported by /health. The label recognizes decoded bundle, encrypted bundle,
gzip prefix or unknown. No body, query, credential or arbitrary header is
retained, logged or reflected. Labels are hints, not payload validation.
Invalid framing/oversized bodies retain the existing 400/413 behavior; rejected
attempts are counted but do not increase discarded-body byte count.

After a complete admitted upload the HTTP response is 200 with binary gzip
RESULT 0BADC0DE, a deliberate protocol failure. It never sends SUCCESS for
unstored data. VCFIELDLIST_SIZE covers the compressed response metadata. There
is no upload persistence, download round trip, account authorization or profile
write isolation. No files are extracted or written by the handler.

Native evidence: 1637580 checks data/account/platform prerequisites then looks
up 8290B650; 16371D0 builds request fields. Upload input callback 16370D0 streams
from the supplied data pointer and reduces remaining bytes; 1636F80 completes
the consumer. USERDATASYNC upload callback 257E10 stores the result, and
PerformUpload sets userdata+28558 only on SUCCESS. This establishes the need
for real upload completion, not the complete on-wire request/storage contract.

Live use requires the established build-specific routing harness and verified
backups. Running this server alone does not redirect the game. Raw assets,
profile bytes and runtime harnesses remain private/ignored. Do not retry
MyCAREER expecting this deliberate failure probe to unlock it.


## Initial live transport result

October 24: no-debug backed-up run served login/account and two empty-enumeration
cycles, each followed by an upload to confirmed service 8290B650. Both requests
were 84232 bytes with VCFIELDLIST_SIZE=208. Their first four body bytes did not
match the three labels; the default probe retained no body data. Both deliberate
failure replies propagated to frontend result 044B01E6/detail E7452199; profile
entry field stayed zero and the security session stayed present/error zero.
This confirms transport dispatch and a failure path, not accepted upload syntax
or a profile-save round trip. Native UserData changed during this test, so the
next experiment requires a refreshed backup. Routing was restored and verified,
and normal close succeeded. An additional ordinary launch was closed before
routing when the backup precheck found that changed UserData.

A separate ignored private research harness is prepared to preserve only bytes
after the reported request boundary on a subsequent failure test. Request
metadata is discarded. Its boundary interpretation remains a hypothesis until
payload inspection. This is separate from the repository probe's discard-only
policy; no private profile payload will be committed or published.
