# Endpoint inventory

No service endpoint or protocol is verified yet. The following candidate hostname was
observed in a host-wide capture; DNS traffic has not been attributed to the game process.

| Host or IP | Port | Protocol | Trigger | Evidence |
| --- | --- | --- | --- | --- |
| nba2k20-ws.2ksports.com (candidate) | Service port unknown | DNS AAAA lookup observed; application protocol unknown | Steam launch and user-reported CONNECT attempt | game-launch-001: query frames 686 and 2063; response frames 690 and 2064 |

Both observed DNS responses had RCODE 0, zero answers, and an authority SOA record
whose primary server was ns.take2games.com. This indicates no AAAA answer in these
responses, not an NXDOMAIN response or proof the service is unreachable over IPv4.
No A lookup or TLS server name for this hostname was observed in this capture.
Do not use the DNS resolver's address/port as the application's service endpoint.

## Process-correlated connection — connect-002

| Destination | Port | Transport | Evidence | Result |
| --- | --- | --- | --- | --- |
| 104.255.107.132 | 20217 | TCP | NBA2K20.exe process snapshots show SynSent; capture frames 824, 881, 923, 1097, 1345 | SYN attempts only; no completed handshake observed |

Read-only DNS cache inspection after this capture mapped nba2k20-ws.2ksports.com to
104.255.107.132. This is local cache evidence, not a newly captured A response.
ICMP type 11/code 0 messages in frames 828, 883, 927, 1106, and 1348 quote these
attempts. Their nested TCP headers must not be counted as server application replies.
Process attribution confirms the attempted destination; the application protocol and
server response format remain unknown. Address mappings can change over time.

## Static URL evidence

The executable contains `https://nba2k20-ws.2ksports.com:20217/Session` at file offset
0x2978870. See static-analysis.md for provenance. This corroborates the hostname/port
and gives a candidate HTTPS path; no HTTP method, TLS behavior, or payload is verified.

## Runtime request construction

Runtime-002 WinHTTP observation confirmed host nba2k20-ws.2ksports.com, port 20217,
method POST, and path /Session/login. WinHttpSendRequest declared total body length
592 bytes on both observed sequences. The URL scheme remains supported by static
evidence; TLS/request flags were not logged. No server reply or actual body transfer
was established. See runtime-observation.md for argument provenance and limits.
