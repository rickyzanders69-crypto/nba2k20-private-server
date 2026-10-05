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
