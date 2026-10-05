# Configuration registrations — October 5, 2026

Status: code-derived registrations, not recovered server configuration or working
MyCAREER/MyPARK. RVAs apply to the executable hash in static-analysis.md.
The game remained running during read-only code/image-constant inspection.

## Registration and population

Routine 0x1cf2d10 looks up an entry by the supplied name through 0x1cf2640 and
creates one through 0x1cf16f0 if absent. The creation routine grows receiver+0x30's
pointer array, allocates a 0x38-byte entry, stores its owning receiver at entry+0x10,
and hashes the supplied name through 0x1d375f0 into entry+0x18 at 0x1cf183f.
Receiver+0x50 is the entry count; receiver+0x54 is capacity.

The registration routine compares the supplied text with entry+0, replaces that
text when changed, and updates its hash at entry+0x1c. Its event path uses
identifier 0xe0287d34. Text supplied at a registration site may be built-in/default
configuration; its content and precedence against server-supplied data require
separate inspection. The registration name is not automatically a required
login response field.

## Reviewed names

Each name below is an exact image literal loaded into the registration function's
name argument (r8), rather than a guessed hash reversal. This is a selected catalog,
not a complete inventory. Raw byte searches produced candidate call sites; the
listed sites were checked as decoded instructions and argument construction.

| Name | Literal RVA | Registration call RVA |
| --- | --- | --- |
| VCONLINE_SESSION | 0x2b9e508 | 0x1f0aee7 |
| NEIGHBORHOOD_EXPERIENCE | 0x218b8d0 | 0x4142e5 |
| MYCOURT | 0x2955850 | 0x1587a8f |
| GYM_CONFIG | 0x29600d0 | 0x1597b94 |
| ADHOCLOCKERROOM_CONFIG | 0x207e3c8 | 0x23c06c |
| TIMEOFDAY_CONFIG | 0x217f940 | 0x3ea239 |
| EVENT_PRIZE_MENU | 0x2189fd0 | 0x40514b |
| REP_PROGRESSION_MENU | 0x22aaa50 | 0x7382f4 |
| WHOSONLINE_MENU_CONFIG | 0x28ef5c0 | 0x1292c1c |
| VCONLINE_EVENT_RATE_LIMITER | 0x2ba0f88 | 0x1f22d4e |
| VCTELEMETRY_EVENT_RATE_LIMITER | 0x2ba13b8 | 0x1f23b99 |

The names suggest subsystems but do not establish playable game-mode dependencies.
No configuration values, account information or session keys were extracted.

## Session configuration consumer

Routine 0x1f0ae60 registers VCONLINE_SESSION at 0x1f0aee7, then requests identifier
0x8ec29c57 through 0x1cf2490 at 0x1f0aef4. Independently computing CRC-32 of the
exact program name gives 0x8ec29c57, corroborating the name/identifier link.

The subsequent code uses another collection and looks up identifier 0x3a60fe52
through 0x1ced530 at 0x1f0af0d. A zero result leads to error identifier 0x335b2040
through 0x1f0be30 at 0x1f0af26. A nonzero result supplies a count extracted from
its header and an iteration through 0x1cea9c0 at 0x1f0af95. Another conditional
lookup uses 0x2e6bc5cc at 0x1f0af57/0x1f0af6f.

The inspected section does not prove those latter identifiers are JSON properties
inside VCONLINE_SESSION: the collection used there comes from a saved caller
argument. Their names, exact types, and relation to the registered configuration
remain unknown. Keep those evidence paths separate.

## Event subscribers

Decoded construction sites pass event 0xe0287d34 to 0x1d4a4c0 at 0x1af257,
0x1b2177, 0x1cd867d, 0x1f22d02 and 0x1f23b5a. The last is constructed beside
the telemetry rate limiter. This supports a shared event subscription mechanism;
actual callbacks and resulting service behavior still need virtual-target tracing.

## Next evidence gate

Trace the caller-provided collection used by 0x1f0ae60 and getter 0x1cf2490 to
separate configuration lookup from service/session input. Inspect the built-in
configuration's structure without treating defaults as a captured server response.
A loopback test remains pending a supported response schema and isolated cache/profile
handling. No game file, cache or save was modified and no fabricated response sent.
