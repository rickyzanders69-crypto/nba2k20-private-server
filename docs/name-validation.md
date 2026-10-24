# Local name-validation experiment

October 24: the user and screen observations confirmed that typing worked but
Done returned first/last name fields to --. No visible warning was observed.
Restarting the existing loopback listener did not correct this behavior.

Read-only build-specific code inspection found name editor paths at 13376A0,
13377E0, 1337910 and 1337A50. After a changed value and successful text-dialog
completion, the online predicate 163D840 leads to 1651920. Any non-SUCCESS return
prevents copying the edited name to its destination. This explains a plausible
silent rejection path; it is not yet a sampled return from this user's action.

1651920 looks up service 0635C793 before checking built-in name data. It builds
up to two repeated narrow strings under field 6E46752F. Callback 165BFE0 reads
RESULT and requires a 6E46752F array; each boolean must equal 1 or it sets
17E2296A. Missing array sets D35EB7A9. The previous catalog omitted this service.

The explicit --name-validation option requires --profile-store and advertises
only the additional loopback route. The experimental route accepts bounded raw
or gzip field-list requests with one or two names and returns a boolean for each.
Local syntax permits 1-20 ASCII letters, apostrophe, period, space and hyphen,
with at least one letter. It does not reproduce official moderation or Unicode
name support. Names and request metadata are not logged or stored by this route.
Malformed requests fail closed. No client code, online flags or name fields are
patched. Live test: two successful responses were counted, and the user reached the
completed PASS-FIRST WING build screen. This confirms progression past the name
block in this test; career gameplay and save/reload remain unverified.

```powershell
python -m server.research_server --profile-store captures/my-local-profile-store --session-update --name-validation
```

The game must receive a fresh login catalog for the new service. The backed-up
host test uses the existing verified runtime routing process separately.
