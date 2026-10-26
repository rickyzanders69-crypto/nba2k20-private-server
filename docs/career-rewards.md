# Private career reward policy

Requested rule: 100000 local VC total per completed NBA regular-season or playoff
game. Team joining remains free. This is private-server currency only.

## Implemented and tested

configs/career-rewards.json configures completed_nba_game_vc to 100000.
The opt-in server ledger stores immutable per-game payouts in SQLite, keyed by
canonical account, career, season and scheduled-game identity. An immediate
transaction makes concurrent retries pay once. Restarting or changing the reward
policy does not pay a recorded game again. New games use the current policy.
Balance is computed from committed ledger entries, so balance and credits cannot
be split across separate writes. FULL synchronous transactions are requested;
this is not a guarantee against every filesystem or hardware failure.

Only a trusted game-completion adapter may call credit_completed_game. It must
verify completion and account/career ownership and derive stable schedule IDs.
A client-generated request ID is insufficient. The ledger rejects unverified,
quit and intro-game calls; a trusted caller can still lie, so this method is not
an authentication or match-validation boundary. No public payout endpoint exists.

```powershell
python -m server.research_server --profile-store captures/my-local-profile-store --session-update --name-validation --reward-ledger captures/local-vc.sqlite3
```

Optional --reward-policy selects another policy file. Ledger requires profile
storage. Health explicitly reports game_protocol_connected=false. Default probe
modes do not create a reward ledger. Keep the database in ignored captures/.

## Not integrated with native gameplay yet

The game is not currently credited by this implementation. The native earned-VC
request format, authenticated/canonical game identity, completion verification,
earn-result response and balance synchronization still need a verified adapter.
Changing a displayed salary or invoking a ledger call manually is not proof.
The game may cache a different balance until the real balance protocol is wired.

Read-only build inspection found OnlineVirtualCurrency_Earn around 132E810;
its dispatch setup uses identifier 5008DCB8 at 132E953. EarnResultCallback starts
132F6A0 and handles SUCCESS and partial event-denial results separately. Response
field C396C426 is inspected for event failures, and 1333B40 examines 93B1E1E4.
These are leads, not a complete response schema or validated game-completion
identity. Raw code snapshots stay ignored. No new VC service is advertised yet.

Tests cover policy validation, restart recovery, distinct games and accounts,
concurrent duplicate submissions, invalid identities and non-NBA/unverified
rejection. All 92 repository tests pass. Required live acceptance: complete one
NBA game, earn exactly 100000, replay the same submission without another credit,
restart game/server and verify the same balance and usable saved career.


## Native transport probe

--vc-probe requires --reward-ledger and adds confirmed native service identifiers
8623772D and 8C262990 for balance, plus 5008DCB8 for earn. Native shared dispatch
13340C0 performs service lookup; balance callback 132FC00 calls 1333B40, which
reads qword field 93B1E1E4. The loopback balance response returns the committed
local-research-player ledger balance. This synthetic single identity is not an
authenticated multi-user economy and does not import an official VC balance.

Earn probe requests are bounded to 64 KiB. They deliberately return failure
0BADC0DE, never call the credit method, and retain only field IDs/type names and
record count (at most 128 field descriptions), never values or raw bodies.
Malformed/unknown field-list forms are reported only as parsed=false. This
allows identifying completion fields before trusting any game claim. No successful
payout, item purchase or arbitrary reward event is implemented by the probe.

Live checkpoint: fresh login advertised the routes, the game called balance once
and committed a native userdata upload. User screenshot shows the regular career
hub after the native skip and team selection. Earn submission has not occurred.
The 100000 payout remains gated on a verified NBA completion adapter. The test
listener has a 30-minute bounded window and restores runtime pointers afterward.

## October 26 explicit upgrade-test funds

At the user's explicit request, added operator-only `grant_test_vc` with a
separate `test_grants` table. Grants use a unique operation, validate amounts,
commit with FULL synchronous storage, verify readback and reject operation
reuse with changed account/amount. Balance sums genuine rewards plus test
grants; no completed game is invented and there is no HTTP grant route.

Before changing the live ledger, the server stopped and SQLite backup verified
integrity and existing reward rows at
`captures/backups/vc-grant-20261026-120815`. The one-time
`attribute-upgrade-test-20261026-100k` operation credited exactly 100000 VC.
An operator balance-response check returned 100000, and the subsequent user
screenshot independently confirms the game displays 100000. All 111 tests pass,
including concurrent/restart grant deduplication and reward/grant separation.

The screenshot's x34 cart totals 3400 VC but displays PURCHASE FAILED. Balance
remains 100000; checkout and durable upgrade application are not implemented.
