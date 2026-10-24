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
| Shared frontend predicate | Metadata conditions pass; exact dialog additionally checks profile +28558 and restrictions | Sample exact profile/config conditions; satisfy native lifecycle |
| Session maintenance /Session/update | Minimal opt-in response survived three renewals in one no-debug run | Repeat across fresh sessions; lifetime, error and timing semantics |
| Profile uploads | Confirmed service routed; two deliberate failure replies consumed; body 84232 bytes, reported metadata boundary 208 | Validate payload framing, persistence, true acknowledgement and reload |
| Boot configuration/content dependencies | Incomplete inventory | Required manifest/config/CDN requests and accepted responses |
| MyCAREER entry | Still displays online required | Menu accepts a stable complete connection |
| Career create/load/play/save | Not verified | Career services, one playable session, save/reload without loss |
| MyPARK | Not implemented | Session discovery, world/player state, synchronization and two-client test |
| Stability | Some game exits occurred during both debug and no-debug tests | Reproducible crash evidence and stable repeated connection runs |

Current priority: the native profile-upload lifecycle, now linked to an extra
field required by the exact MyCAREER dialog path. Session renewal alone did not
resolve it. Avoid unchanged menu retries or forced online flags.
The opt-in server consolidates the accepted subset so future experiments can
change one response at a time. /Session/update and upload successes must not be
invented to hide missing behavior.

Last live core-server run observed login, account, enumeration, download, consumed
staging and one /Session/update request. It reused login framing for update in a
private experimental version, then the user reported a game crash. Causation was
not established; no matching fault event/dump was found in the checked locations.
This historical response was replaced with a separate minimal opt-in renewal
probe. The October 24 follow-up below supersedes the unsupported-update status.

October 24 follow-up: one fresh backed-up run accepted login/account/profile,
two enumeration/download cycles and three minimal renewals. Security error
remained zero, a session key stayed present, and pending request cleared in
samples after renewal. All shared-predicate metadata checks passed. The user
still observed MyCAREER's online-required dialog. Ended the bounded test and
verified URL/PLS pointer restoration, then closed the game normally. Thus lack
of a renewal reply alone does not explain the remaining entry failure. No exact
menu rejection callsite or missing gameplay service is identified yet.
