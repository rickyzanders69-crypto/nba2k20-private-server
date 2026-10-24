# Local profile probe server

The default server still returns 501 for game POST routes. This explicit research
mode makes the previously accepted response subset reproducible from tracked
code. It is not full online authentication or a playable private server.

From the project folder, with Python 3.10+:

```powershell
python -m server.research_server --profile-bundle captures/profile-candidates/userdata-online-candidate.local.bin
```

The file is a private decoded online-section research candidate, not a shipped
asset. Each developer needs their own legitimate local data. The parser validates
bounded structure, one section 01B49992, and traced checksums; that does not prove
arbitrary profile semantics. CLI reads at most 16 MiB plus one sentinel byte.
Keep the file and all personal save data ignored by Git.

The server binds only 127.0.0.1. Port may be selected explicitly; catalog URLs
use the actual bound port. Request bodies are bounded to 1 MiB and discarded.
Duplicate length/transfer framing is rejected. Headers, query values, credentials
and request bodies are not logged or reflected. /health exposes only known route
response counts and explicit incomplete-compatibility flags.

Supported response subset: /Session/login, /research/account-data,
/research/userdata-enumerate, /research/userdata-download. Download metadata must
include 53D25BE9=payload length, and VCFIELDLIST_SIZE covers only the gzip prefix.
The session key value 1 and content ID 1 are research fixtures, not account
credentials. No real account service, permission system or identity proof exists.

/Session/update returns 501 unless --session-update is also supplied. That flag
adds a separate experimental renewal response: SUCCESS plus the same synthetic
session key 1, with no catalog or profile payload. Offline review found a shared
login/update completion handler requiring these fields and skipping catalog
replacement when that field is absent. See session-update-contract.md. This is
code-derived evidence, not a successful live renewal or a MyCAREER fix. The probe
does not authenticate the caller, rotate keys or implement a real session store.
Uploads remain 501 unless --upload-probe is explicitly added. That separate
probe returns a deliberate binary failure after bounded body discard; it never
claims to save a profile. See profile-upload-probe.md. No upload persistence or
deletion exists.

Running this server does not redirect the game by itself. The build-specific
runtime routing experiments remain private and require verified backups. Serving
profile data can let the native client stage/apply it and change local saves;
the server itself does not patch an executable, install certificates, change
DNS/firewalls or provide save isolation. Stop with Ctrl+C.

For separate validated upload storage, use --profile-store instead of
--profile-bundle. See local-profile-store.md for its single-profile limitations.
