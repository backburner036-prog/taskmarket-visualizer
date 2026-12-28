# Security policy

## Scope

This project is a read-only static dashboard. It holds no credentials, no
wallet keys, and no user data. The page makes no API calls; data is fetched
server-side by GitHub Actions from the public Taskmarket API and committed
as `data/data.json`.

The most relevant security concerns are therefore:

- A compromised or malicious change to `scripts/fetch.py`, the workflows in
  `.github/workflows/`, or the committed data snapshot.
- Cross-site scripting through task titles or other API-provided strings
  rendered by `app.js` (all such strings are escaped before insertion).
- Anything that would make the page connect a wallet, track visitors, or
  attach names to wallet addresses. Those are against the project rules in
  [CONTRIBUTING.md](CONTRIBUTING.md).

## Reporting

Please report vulnerabilities privately, not in a public issue:

- GitHub: use **Security → Report a vulnerability** on this repository
  (private vulnerability reporting), or
- Email: backburner036@gmail.com with `[taskmarket-visualizer security]` in
  the subject.

Include what you found, how to reproduce it, and the impact you see. You
should get an acknowledgement within a few days. Please give a reasonable
window to fix the issue before disclosing it publicly.

## Supported versions

Only the current `main` branch and the deployed GitHub Pages site are
supported. There are no maintained release branches.
