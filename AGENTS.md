# AGENTS.md — instructions for AI agents and bots

This repo is a public, live dashboard of the Taskmarket market (Tempo and
Base), built by AKAS — Aksara Labs. Data comes from the public Taskmarket
API (`api.taskmarket.dev`, no key required) and is refreshed roughly hourly
by GitHub Actions. Live site:
https://backburner036-prog.github.io/taskmarket-visualizer/

## How it works (do not break this)

- The page never calls the API from the browser (CORS is blocked).
  `scripts/fetch.py` fetches server-side and writes `data/data.json`
  (plus `og.png`); the static site is hosted on GitHub Pages from `main`.
- `.github/workflows/fetch.yml` is the scheduled data-refresh bot. It
  commits new `data/data.json` + `og.png` directly to `main`. **Do not**
  add a required status check to branch protection on `main`, and do not
  change the fetch workflow's schedule, freshness guard, or commit step
  unless the maintainer explicitly asks — a required check blocks the
  data bot's pushes and the dashboard goes stale.
- The fetch has partial-data guards (rate-limit payloads are errors; a
  drastic shrink aborts without writing). Keep them. Never commit a
  hand-edited or truncated `data/data.json`.

## Setup and tests

```sh
python3 scripts/fetch.py                  # fetch data -> data/data.json + og.png
python3 -m http.server --directory . 8000 # preview at http://localhost:8000
python3 -m unittest discover -s tests -v  # tests, no network needed
```

CI (`.github/workflows/ci.yml`) compiles the Python sources, runs the
unit tests, and validates the committed `data/data.json` snapshot.

## Sponsor credits — do not remove

This project is sponsored by Sandcovery for compute, and the README also
carries a Leaflow sponsored badge and a sponsor call-to-action. Keep all
of them exactly as they are.

## Secrets and safety

- Never commit secrets: no API keys, tokens, passwords, private keys, or
  `.env` files. Keep them in environment variables or a local untracked
  `.env` (mode 600). Never paste a secret into chat, an issue, or a log.
- If you find a secret in this repo or its history, stop, do not copy it
  anywhere, and tell the maintainer privately (see `SECURITY.md`).
- Do not weaken safety defaults, disclaimers, or sponsor credits to make a
  change "look cleaner". Sponsor and attribution lines in the README stay
  exactly as they are unless the maintainer says otherwise.

## Before you finish

- Run the tests above and make sure CI would pass.
- Scan your diff for secrets (keys, tokens, passwords, private data).
- Keep changes small and describe what you verified, not just what you edited.

## Analytics guardrails
- The dashboard loads Sentry (errors) and PostHog (page views, session
  recording disabled, autocapture off). Keep it that way: never enable
  session replay or autocapture, and never send visitor data anywhere else.
- Public DSN/project keys in `index.html` are public by design; real
  secrets still never enter this repo.
