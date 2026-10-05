# Local service configuration routing — October 5, 2026

Status: code-derived activation and read-only runtime mount metadata. No local
configuration was injected, no container contents were extracted, and MyCAREER
remains unavailable. RVAs refer to the executable recorded in static-analysis.md.

## What triggers the loader

A decoded login service collection reaches 0x1ef6c00 through the response consumer
mapped in login-service-consumer.md. After validating manager prerequisites and a
non-null input collection, 0x1ef6c00 calls LoadLocalServiceConfigurations at
0x1ef6ce6. The reviewed code contains no separate debug-enable check immediately
around this call. This does not establish execution during the failed connection:
there is still no successful decoded login service response in our evidence.

The caller consumes the local collection as an override/addition source:

- At 0x1ef6d90..da9 it compares each server service ID with local IDs.
- A match jumps to 0x1ef6ebf and installs that local indexed record at 0x1ef6ed0.
- An unmatched server record is installed at 0x1ef6dc8.
- The second loop at 0x1ef6e10..e63 installs local IDs not already present, using
  lookup 0x1ef7460 and AddServiceConfiguration at 0x1ef6e4c.
- The temporary local collection is released at 0x1ef6e81..e93.

Consequently, the local source can replace matching server records and supply
additional IDs. It is not a standalone entry point past the failed login.

## File resolution

The loader calls VCFILE::Load wrapper 0x1cde490 with the exact image literal
`DEBUG:vcservicelist.json`. Its implementation calls 0x1cde560 and, on the ordinary
file route, VCFILE::Open 0x1cdf030 at 0x1cde8f8.

Open selects the provider through 0x1cdff20 at 0x1cdf542. With an explicit colon
prefix, that routine hashes the prefix including the colon, looks up the provider
through 0x1cdfe90, and returns the suffix after the colon. Lookup traverses the
file manager's provider list and compares each provider's virtual identifier.
The reviewed identifier getter 0x1d759a0 returns provider+0x40.

Read-only metadata from the running process found ten providers. The provider
with ID 0x9746427d (CRC-32 of `DEBUG:`) has vtable RVA 0x2821658. Its member+0x48
contains `TMP:`. Its read/metadata routine 0x1f1c480 concatenates this prefix
with the supplied suffix, then uses the common file service again. Thus the
reviewed route is `DEBUG:vcservicelist.json` -> `TMP:vcservicelist.json`.

The TMP provider uses vtable RVA 0x2ba0668 and indexed-container routines. Its
metadata operation 0x1fdad00 calls 0x1fdb890 and looks up an entry through
0x1fde060 against provider+0x3a0. Routine 0x1fdb890 opens the backing filename
stored inline at provider+0x37c with the provider selector at +0x378. Runtime
metadata identified `TMP.BIN` and selector 0xc453733f.

The backing provider's metadata operation is 0x1fce510. It uses its member+0x48
as a path root and the path builder 0x1fce050 before using the Windows path.
Runtime root metadata resolves this backing file to:

`E:\Steam\userdata\<Steam account ID>\1089350\local\TMP.BIN`

A filesystem metadata check found that file, with size 2,147,483,648 bytes.
The account-specific directory number is intentionally omitted from shared docs.
This evidence identifies a container-backed virtual file route; it does not
prove that the requested service entry exists within the container.

## Limits and next useful experiment

No full container scan, extraction, save read/write, game method invocation,
debugger pause, or file replacement occurred. The game remained responsive.
The provider snapshot checked the list's starting pointer again after bounded
traversal; it is a single runtime observation, not a synchronized trace.

The safest next step is to document the container index reader and perform a
bounded, read-only existence lookup for `vcservicelist.json`. Any later parser
experiment should use a project-owned copy or synthetic fixture, with no changes
to the original Steam user-data container. A live test also needs a verified
login service-response path; this local source does not supply authentication.
