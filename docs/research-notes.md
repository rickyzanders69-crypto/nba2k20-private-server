# Research notes

## October 5, 2026 — User-supplied UI evidence

Evidence: two screenshots supplied by the user in the project discussion. Original
screenshots remain outside Git; no packet capture was supplied with them.

### Confirmed observations

- Selecting MyCAREER showed: "You must be online to enter MyCAREER".
- A subsequent screenshot showed an online-services connection error with code
  `4b538e50`. The dialog directs the user to the NBA2K status website.
- The earlier menu screenshot contains a CONNECT option. The user discussed trying it;
  the exact actions and timing between the screenshots have not been independently verified.

### Not established

Game build, launcher, existing/new career choice, request destinations, DNS results,
TLS behavior, protocol framing, and the underlying cause of the error remain unknown.
No outgoing data or successful authentication exchange was captured in these screenshots.
The status URL displayed in the dialog is not evidence of a backend connection endpoint.

### Next experiment

Record the exact build and launch method, then make a short baseline and CONNECT-attempt
capture following setup.md. Record button-click timing and the resulting error. Compare
metadata and corroborate candidate connections with process evidence before implementing responses.

For each attempt, record date, game version, steps, error text, capture filename, and observed connections. Separate observations from hypotheses.

## October 5, 2026 — game-launch-001

### Confirmed observations

- Read-only Steam manifest inspection identified NBA 2K20 app ID 1089350 and installed
  Steam build ID 5023733. This is a launcher manifest build ID, not a verified in-game version.
- NBA2K20.exe was launched through Steam and its running process was verified.
- A non-promiscuous Ethernet capture began before launch. It contains 4,922 packets
  over 100.822 seconds, approximately 12:07:14–12:08:55 America/Los_Angeles.
- The user supplied an error screenshot after being instructed to select CONNECT;
  it shows error code 4b538e50. Exact button-click and error-display times are unknown.
- Metadata export and report succeeded: 1,342 outbound packets in 40 destination groups.
  Counts include background host traffic and do not identify game requests.
- DNS AAAA queries for nba2k20-ws.2ksports.com appear in frames 686 (17.564 seconds)
  and 2063 (39.858 seconds). Responses 690 and 2064 have RCODE 0, zero answers, and
  one authority SOA record. No A query or matching TLS server name was observed.
- A TCP process snapshot was attempted after the error; it cannot recover historical
  process ownership or attribute the earlier DNS packets.

### Limits and hypotheses

The hostname is a candidate because of its game-specific name and its appearance
after launch. Repeated timed attempts and process correlation are still required.
Missing AAAA answers alone do not establish the cause of the error; IPv4 resolution
could be cached or absent from this capture. No verified request/response schema,
authentication exchange, application service port, or successful session was obtained.
An interrupted capture process returned a nonzero exit; capinfos and TShark both read
the saved capture successfully. Final capture drop statistics were not available.

Raw capture, metadata report, and process snapshot remain in ignored captures/.
No local addresses, personal hostnames, account identifiers, or packet payloads are
included in these shared notes.

### Next experiment

Record a short menu baseline and a separate CONNECT-only attempt with precise click
timing and live process connection snapshots. Inspect existing DNS cache entries for
the candidate hostname without clearing the system cache. Determine whether IPv4
connections occur and corroborate ownership before implementing any responses.
