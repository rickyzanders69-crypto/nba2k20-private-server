# Single-profile loopback storage

This explicit research mode validates and stores native online userdata bundles.
It is not complete authentication, multi-user hosting, career persistence or Park.
Do not expose it beyond loopback. The server cannot redirect the game by itself.

```powershell
python -m server.research_server --profile-store captures/my-local-profile-store --session-update
```

Use an ignored directory inside the project. The store initially has no profile.
Enumeration returns count zero, which the recorded userdata reader treats as a
failure and then reaches native upload. This behavior was observed in a deliberate
failure experiment, not assumed from a generic empty-list convention.

Login advertises account, enumeration, download and upload. A bounded upload must
have one valid numeric VCFIELDLIST_SIZE marking its metadata prefix. Only the
remaining payload is stored: it must parse as exactly one online userdata section
01B49992 with reviewed bundle checksums. Request metadata, headers and query values
are discarded. Invalid framing/bundles return an error, never upload SUCCESS.

Validated uploads are written as content-addressed revisions under objects/.
The file is flushed, fsynced and read back; an atomic current-pointer replacement
selects the revision. The selected bundle is read and revalidated before SUCCESS
is built. Previous revisions remain available. Interrupted pointer updates can
leave an unselected revision; the previously selected one stays readable if the
pointer replacement did not occur. File fsync/readback is not a guarantee against
all power-loss/filesystem failure scenarios. Storage errors return 503 without
acknowledging upload success.

Enumeration of a saved profile reports count 1, exact payload length and synthetic
content ID 1. Download returns the saved native bundle unchanged after gzip result
metadata with field 53D25BE9 equal to payload length. VCFIELDLIST_SIZE covers only
that response prefix. Missing profile downloads return 404. A new server instance
recovers and validates the current revision; corrupt state is rejected.

This is one local research identity, using synthetic session/content IDs. It does
not authenticate callers or separate accounts, validate career semantics, process
other game service IDs, or implement MyPARK. Compatibility flags remain false.
Native profile operations may change game saves: verified backups are required
for the separate build-specific host routing tests. No online flags are patched.

Evidence: a private native upload had 208 metadata bytes followed by an 82632-byte
BNH bundle. Parsing validated one online section and all reviewed checksums. A
private offline store/readback test preserved it exactly. PrepareUserDataForUpload
copies primary data to job+1C8 and sets job+28720=1, the clone's +28558 field, before
packing; successful native PerformUpload sets the source field at 257C1E. These
code paths support testing real persistence and acknowledgement. They do not by
themselves establish MyCAREER entry.

October 24 live test: the server validated and durably committed native uploads;
the native source profile entry field became nonzero and session error stayed
zero through three renewals. The user reported no sync error, then a MyCAREER
cutscene and MyPLAYER appearance setup. Name entry currently accepts typing but
does not retain the confirmed first/last name, blocking further progression.
The cause is unconfirmed. Gameplay and career save/load remain unverified.

81 offline tests currently pass, including restart download round trip, malformed
upload rejection, immutable revision retention, corrupt-pointer/object rejection,
and injected disk-commit failures without success acknowledgement. Test fixtures
contain synthetic TESTONLY/VERSION2 data, not game profiles.
