# Loopback research server

This is a runnable fixture transport, not an NBA 2K20 backend. It cannot authenticate
an account, load a player, restore MyCAREER, or connect MyPARK players.

From the project root, with Python 3.10 or newer:

```powershell
python -m server.research_server --port 20218
```

It binds only to 127.0.0.1. Press Ctrl+C in its terminal to stop it. If the port is
occupied it fails; it never stops another process or changes network configuration.
This work session started it in a hidden process, with process ID recorded locally
in ignored captures/research-server.local.pid. This process ends at system restart.

| Request | Behavior |
| --- | --- |
| GET /health | JSON reports synthetic-research mode and game_compatible=false |
| GET /research/service-fixture | A gzip-wrapped binary collection of two invented service entries |
| GET /research/login-subset-fixture | A compressed three-field invented subset with nested service records |
| POST, including /Session/login | HTTP 501: game protocol not implemented; body is not read or echoed |
| Other GET paths | HTTP 404 |

The fixture contains made-up IDs 1 and 2, local-only example strings, and no account
or session credentials. Its supported marker framing is code-derived; its values
are invented. Responses carry Content-Length, Content-Encoding where appropriate,
X-Research-Only=true and Cache-Control=no-store. Request paths/headers are not logged.
Connections close after each response and have a five-second socket timeout.

Do not redirect the game to this server. It intentionally does not answer the
production login endpoint successfully. No hosts/DNS, certificate, game executable,
original container or save was changed. It is a reusable transport harness for
future evidence-backed fixtures.

## Verified in this work session

The full suite has 27 passing tests. Four integration tests open actual loopback
HTTP connections, verify health, binary/gzip transfer and byte count, check the
first identifier record against independent bytes, and require login refusal
without reflecting a supplied private marker. The server was separately launched
on port 20218; its health check succeeded and the listener was verified on
127.0.0.1 only. A fixture transfer test proves our transport and inspector agree,
not that the game accepts the response.

## What still prevents playable modes

1. No accepted replacement login response or session lifecycle has been verified.
2. Real enumerate/download service URLs and selected format values are missing.
3. Career/profile schemas and create/load/progression behavior remain incomplete.
4. MyPARK lobby, peer/game synchronization and persistence have not been implemented.

The nested fixture and its limits are documented in [login-subset-fixtures.md](login-subset-fixtures.md).

Existing code has now confirmed the URL/method argument roles; see
mycareer-remote-read.md. Further game-side experiments must address these missing
requirements individually and record observed behavior before claiming compatibility.

## Opt-in negative login probe (October 23, 2026)

```powershell
python -m server.research_server --negative-login --port 20218
```

This mode answers only POST /Session/login with HTTP 200 carrying a gzip-wrapped
binary RESULT of 0BADC0DE (deliberate failure). It supplies VCFIELDLIST_SIZE equal
to the compressed body length and does not set HTTP Content-Encoding. A live
build-specific routing experiment confirmed that the game decoded this result;
it did not enter MyCAREER. The server does not redirect the game by itself.

The binary header matters: code at RVA 1F067E0 reads VCFIELDLIST_SIZE to allocate
the inbound buffer. Sending only Content-Length produced NOT_IMPLEMENTED in our
previous experiments. The successful observed fixture had both lengths set to
35. This observation does not establish header rules for every other format.

Negative mode requires exactly one decimal Content-Length of at most one MiB
and rejects Transfer-Encoding; bodies are drained in bounded chunks and discarded.
Other POST paths and default mode retain HTTP 501 behavior. No success response,
account/session key, persistence or gameplay implementation is provided.

## Session-key boundary probe

`python -m server.research_server --missing-session-key` returns the same binary
wire envelope with RESULT=SUCCESS and deliberately omits SESSION_KEY. The live
client decoded SUCCESS and then returned 6513AD58 at the required-key check.
This flag is mutually exclusive with --negative-login. It is a failure probe,
not a complete success response. See isolated-login-test.md before preparing any
fixture that would pass the key check and reach cache-writing branches.

## Account-data failure endpoint

`python -m server.research_server --negative-account-data` answers POST
/research/account-data (with or without a query string) with the same bounded
binary failure envelope. The live game accepted the separately supplied service
catalog entry and reached this local path. This server mode does not install the
catalog, redirect the client, complete login, or return successful account data.
Other POST routes remain refused. See account-bootstrap.md for the live evidence.

## Experimental minimal account reply

`python -m server.research_server --minimal-account-data` returns RESULT=SUCCESS
only for /research/account-data, with optional query strings. Client code falls
back to its existing identity when the reply omits it; the server never reads or
returns an account identifier. This is an opt-in protocol experiment, not a
complete account/profile service or MyCAREER backend. It cannot log in the game
by itself and continues refusing /Session/login. See account-bootstrap.md for
code evidence and the separately recorded live results.
