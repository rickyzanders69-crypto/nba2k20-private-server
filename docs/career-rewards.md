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
