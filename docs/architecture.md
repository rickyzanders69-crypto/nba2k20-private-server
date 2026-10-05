# Proposed architecture

Candidate components: authentication/session service, MyPLAYER profiles, MyCAREER persistence, and Neighborhood/Park lobbies.

Interfaces and implementation choices remain undecided until network research provides evidence.

The implemented tool is an offline research pipeline:
saved capture -> TShark field export -> client-address filter -> destination report.
It opens no listeners and does not redirect game traffic. `server/` remains reserved
for components justified by verified protocol observations. See `progress.md` for gates.
