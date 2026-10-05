# Read-only executable inspection — October 5, 2026

## Scope and provenance

NBA2K20.exe was read without modification. Steam manifest build: 5023733. Windows
file/product version fields were empty. Executable SHA-256:

`cdd757a2f3f123864539750c0dd194c76901eb997e66bc6cd5ec09d69a59c73a`

No binaries, assets, certificates, keys, or broad string dumps are published. Local
helpers and extracted strings remain ignored. Large asset containers were not unpacked.

## Confirmed static findings

- ASCII literal at file offset `0x2978870`:
  `https://nba2k20-ws.2ksports.com:20217/Session`.
- PE imports include WINHTTP.dll functions for URL parsing, connections, request
  creation, headers, send/receive, read/write, timeouts, and options.
- WS2_32.dll imports use ordinal entries; functions were not mapped in this pass.
- CRYPT32.dll imports include PFXImportCertStore and certificate-store operations.
  Their purpose and relationship to the game service remain unknown.
- WebSocket handshake strings and a WebSocket session diagnostic name are present.
  Their presence does not prove use during CONNECT.

## Relationship to captured evidence

connect-002 established that NBA2K20.exe attempted the corresponding IPv4 destination
on port 20217. No handshake completed. The HTTPS scheme and `/Session` path are static
evidence, not a captured request. Method, headers, payload schema, WebSocket transition,
TLS handshake, authentication, and server responses are unverified.

The five outbound SYN packets had TTL 128. ICMP type 11/code 0 replies quoted them.
An unusually low starting TTL does not explain this observation. A transit-path problem
is plausible; its cause and location are unknown. No active route probes were sent.

## Next evidence gate

Trace endpoint use and request construction, or obtain lawful historical protocol
fixtures/documentation for this game/build. Establish TLS expectations before any
bounded game redirection experiment. Certificate imports alone do not prove pinning,
mutual TLS, or the presence of a usable private key. A generic HTTPS/WebSocket service
does not establish MyCAREER compatibility. Original installation and saves are unchanged.
