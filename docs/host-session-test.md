# Backed-up host session test — October 23, 2026

The user chose to continue on the host with backups. The stalled VM clone was
powered off; neither it nor the original VM was used for this login experiment.

## Backup and working copy

With NBA2K20 closed, copied the complete Steam 1089350 directory (local, remote,
and Steam metadata) and the existing Roaming/2K Sports/NBA 2K20 settings folder.
Fifteen files, 6,194,965,761 bytes total, were verified by SHA-256 against the
bytes read from each source. Source file membership, sizes and modification times
were checked again after copying. No reparse points were accepted.

The preserved backup is under ignored `captures/backups/20261023-033449/`, with
`manifest.local.json` recording source locations, relative paths and hashes.
Account-specific paths and all backup contents stay out of Git. A separate
`captures/host-test-20261023/steam/` working copy was checked against those hashes.
Do not edit the preserved backup or restore files while the game is running.

## Minimal response and observations

Sent a gzip-wrapped binary collection containing only RESULT=SUCCESS and a
synthetic unsigned-qword SESSION_KEY=1. This fixed research value is not an
official account credential or evidence of authenticated identity. The compressed
response was 49 bytes; both Content-Length and VCFIELDLIST_SIZE were 49, with no
HTTP Content-Encoding. No profile, service catalog or nested configuration was sent.

The local listener recorded POST /Session/login. Metadata sampling observed:

| Check | Observed result |
| --- | --- |
| Decoded RESULT | 504521A8 (SUCCESS) |
| Session error after processing | 0 |
| Pending request | Cleared |
| session+1B0 equals the fixed test value | True |
| Active service-manager entries | 0 |
| Career enumerate BA5EBE12 | Absent |
| Career download 9516D8AB | Absent |
| User's MyCAREER entry attempt | Still requires online/connected status |

Thus the low-level security session accepted the response; full application
connection, profile loading and career gameplay did not succeed. Empty services
are a confirmed missing component, not a proven complete explanation for the UI gate.

## Runtime routing and file audit limits

The experiment temporarily replaced the existing empty URL-override string
pointer with a process-private loopback URL. It also temporarily replaced the
physical PLS provider's root-string pointer with the project's working-copy
`local` directory. Build hash, provider vtable and original root matching the
backed-up source were checked first. Both pointers were restored and verified
after processing. Original executable bytes, DNS, TLS and firewall settings were
not changed. Small process allocations remain until exit to avoid dangling reads.

This provider-path swap is **not full write isolation**: files/containers opened
before the swap can retain original handles, and other providers exist. Original
file membership, size and modification-time metadata showed no differences
between the immediate pre-test and post-test snapshots. However, the full content
audit against the earlier closed-game backup found differences in `local/TMP.BIN`
and `remotecache.vdf`; the other 13 files matched. Startup occurred between the
backup and test, and no pre-test content hashes were taken, so these differences
cannot be attributed exclusively to startup or to the session experiment.
The preserved backup remains unchanged. Do not claim the host cache was untouched.

## Next evidence gate

Identify the application's connection/bootstrap checks after security-session
success and the first required service IDs. Supply only code-supported local
service records, then observe their request metadata and response consumers.
Do not treat adding the two career IDs alone as sufficient for online status.
Before broader testing, resolve already-open container handles and verify the
write destinations. Keep successful-session probes separate from the default
research server, which still refuses login unless a failure-probe flag is selected.
