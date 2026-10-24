# Connection and gameplay requirements

This is an evidence-based working inventory, not a complete recovered protocol.
Unknown dependencies will be added as the client reaches them. A successful
fixture, function condition, or HTTP response is not proof of playable modes.

| Component | Current status | Completion evidence still needed |
| --- | --- | --- |
| Backups/recovery | Verified local copies and hash audits available | Refresh before experiments that may change saves |
| Session login framing | Accepted in local experiments; tracked opt-in fixture | Full session semantics, renewal, errors and lifetime |
| Service catalog | Three operation IDs routed successfully | Additional required services identified from actual use |
| Minimal account lookup | State 2 accepted using native identity fallback | Complete account/permission/consent semantics |
| Profile enumeration/download | Framing accepted; native candidate decoded | Robust repeatability across profiles and lifecycle |
| Profile staging/application | Staging and consumption observed; UserData changed | Enclosing sync outcome and save/reload verification |
| Shared frontend predicate | Metadata conditions all pass in one current sample | Actual MyCAREER rejection callsite and any other conditions |
| Session maintenance /Session/update | Request observed | Correct response contract; not login alias; current fixture 501 |
| Profile uploads | Operation ID code-derived; not served | Request metadata/body format, persistence, acknowledgement and reload |
| Boot configuration/content dependencies | Incomplete inventory | Required manifest/config/CDN requests and accepted responses |
| MyCAREER entry | Still displays online required | Menu accepts a stable complete connection |
| Career create/load/play/save | Not verified | Career services, one playable session, save/reload without loss |
| MyPARK | Not implemented | Session discovery, world/player state, synchronization and two-client test |
| Stability | Some game exits occurred during both debug and no-debug tests | Reproducible crash evidence and stable repeated connection runs |

Current priority: session maintenance response semantics and the exact MyCAREER
rejection path, rather than more unchanged menu retries or forced online flags.
The opt-in server consolidates the accepted subset so future experiments can
change one response at a time. /Session/update and upload successes must not be
invented to hide missing behavior.

Last live core-server run observed login, account, enumeration, download, consumed
staging and one /Session/update request. It reused login framing for update in a
private experimental version, then the user reported a game crash. Causation was
not established; no matching fault event/dump was found in the checked locations.
The tracked server now leaves update unsupported. A live retest of that changed
behavior has not yet been performed.
