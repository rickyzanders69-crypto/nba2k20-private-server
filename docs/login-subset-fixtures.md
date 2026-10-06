# Synthetic login subset and nested service fixture

Status: tested offline subset, not a complete login response or accepted session.
The research server never supplies this fixture to /Session/login and the game
has not received it. It contains an invented session value, not a real account key.

## Traced structure

UpdateRequest compares result field e3920695 to 504521a8 at 0x1f17719.
It reads session field da780e45 through the type-6 qword getter at 0x1f17779 and
rejects zero at 0x1f17785. The reviewed unsigned-qword wire setter 0x1cf1140 calls
constructor 0x1cea750, whose 0x1cea75c..766 instructions set internal type six.
This connects the 3d9e5089 wire marker to the observed session getter's type.

The service blob b5017d25 is decoded with mode three and passed to service
installation, as described in login-service-consumer.md. This fixture represents
that blob using the reviewed 36182e83 offset/length record and embeds the existing
synthetic service collection. Its table and payload use the documented framing.

## Tool and bounds

`tools/scripts/login_fixture.py` contains a demo builder and
`inspect_login_subset_fixture(data)`. The inspector accepts raw or gzip outer
buffers and raw or gzip service blobs. It checks exactly one occurrence of each
of the three fields with reviewed types, the result comparison, nonzero qword,
and the restricted five-field service-array shape.

Exact three-field membership and single occurrences are conservative tool policy.
Other real response fields and consumers are deliberately unsupported; the absence
of those consumers here is not proof they are optional. Result/session values are
read only to perform these checks and are never returned or included in errors.
Output reports metadata and always includes game_compatible=false.

The outer and inner response inspectors each enforce the existing one-MiB input
and expanded-data bounds, gzip integrity, reference bounds and terminator policy.
There is only one explicitly selected nesting level, with no arbitrary recursive
blob interpretation. The inspector performs no disk, network or game-memory work.

## HTTP experiment and validation

GET /research/login-subset-fixture on the loopback research server returns a
compressed invented fixture. POST /Session/login continues to return 501 without
reading or echoing the body. The game was not redirected and no game file or save
changed. Only the project-owned research server process was restarted for this update.

Five new tests check independently arranged outer records, raw/gzip combinations,
session-value exclusion, zero-session/wrong-result rejection, wrong types, duplicate
and missing fields, nested corruption, payload bounds, and actual HTTP transfer.
All 27 tests pass. A separate request to the restarted server returned HTTP 200,
a valid gzip subset, two synthetic service entries, and game_compatible=false.

The open game-side gate is still successful login acceptance plus the other
configuration consumers and downstream career/profile behavior. This subset is
an instrument for testing framing, not a substitute for that evidence.
