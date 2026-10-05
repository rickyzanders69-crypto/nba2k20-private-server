# Research notes

## October 5, 2026 — User-supplied UI evidence

Evidence: two screenshots supplied by the user in the project discussion. Original
screenshots remain outside Git; no packet capture was supplied with them.

### Confirmed observations

- Selecting MyCAREER showed: "You must be online to enter MyCAREER".
- A subsequent screenshot showed an online-services connection error with code
  `4b538e50`. The dialog directs the user to the NBA2K status website.
- The earlier menu screenshot contains a CONNECT option. The user discussed trying it;
  the exact actions and timing between the screenshots have not been independently verified.

### Not established

Game build, launcher, existing/new career choice, request destinations, DNS results,
TLS behavior, protocol framing, and the underlying cause of the error remain unknown.
No outgoing data or successful authentication exchange was captured in these screenshots.
The status URL displayed in the dialog is not evidence of a backend connection endpoint.

### Next experiment

Record the exact build and launch method, then make a short baseline and CONNECT-attempt
capture following setup.md. Record button-click timing and the resulting error. Compare
metadata and corroborate candidate connections with process evidence before implementing responses.

For each attempt, record date, game version, steps, error text, capture filename, and observed connections. Separate observations from hypotheses.
