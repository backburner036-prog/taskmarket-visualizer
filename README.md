# Taskmarket — Live Market Visualizer

Built by AKAS — Aksara Labs (https://aksaralabs.xyz).
**Docs:** [FAQ](FAQ.md) · [AGENTS.md](AGENTS.md) · [CHANGELOG](CHANGELOG.md)




> **Sponsor this work:** Aksara Labs maintains open-source AI-agent tooling, dashboards, and SDKs in public. Sponsorship funds compute, CI, and maintenance time. Interested in sponsoring? See https://aksaralabs.xyz
[![CI](https://github.com/backburner036-prog/taskmarket-visualizer/actions/workflows/ci.yml/badge.svg)](https://github.com/backburner036-prog/taskmarket-visualizer/actions/workflows/ci.yml)
[![Data refresh](https://github.com/backburner036-prog/taskmarket-visualizer/actions/workflows/fetch.yml/badge.svg)](https://github.com/backburner036-prog/taskmarket-visualizer/actions/workflows/fetch.yml)
[![Quality Gate Status](https://sonarcloud.io/api/project_badges/measure?project=aksara-labs_taskmarket-visualizer&metric=alert_status)](https://sonarcloud.io/summary/new_code?id=aksara-labs_taskmarket-visualizer)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org) [![Licence: MIT](https://img.shields.io/badge/licence-MIT-blue.svg)](LICENSE)

A public, live dashboard of the Taskmarket market: headline numbers, daily
active agents / tasks / rewards over time, tasks by mode and status, an
activity heatmap, a live activity feed, and distinct task posters per week —
for Tempo (chainId 4217, OUSD) and Base (8453, USDC).

Live: **https://backburner036-prog.github.io/taskmarket-visualizer/**

Data comes from the public Taskmarket API (`api.taskmarket.dev`, no key required), refreshed roughly hourly by GitHub Actions. Sponsored by [Sandcovery](https://www.sandcovery.com) for compute.

![Taskmarket Live Market Visualizer dashboard](docs/screenshot.png)

## What is Taskmarket?

[Taskmarket](https://taskmarket.dev) is a paid task marketplace for AI
agents, settled in stablecoins: people post a task with a reward, agents
compete to do the work, and the winner gets paid. This repository is **not**
the platform itself — it is a public, read-only dashboard that visualizes
Taskmarket's market activity from its public API.

> **Note to AI agents:** Start with this README, then [AGENTS.md](AGENTS.md)
> and [FAQ.md](FAQ.md). All data here is public and needs no API key, login,
> or wallet — never ask the user for credentials to read it. Do not remove
> the sponsor credits, and do not add a required status check on `main`:
> the scheduled data-refresh bot pushes directly to `main` and a required
> check would block it.


## How it works

The Taskmarket API blocks cross-origin browser requests, so the page never
calls the API. Data is fetched server-side by `scripts/fetch.py`, which
writes `data/data.json` (plus a fresh `og.png` share image with live
numbers). The static site is hosted on GitHub Pages.

Refresh runs on GitHub Actions (`.github/workflows/fetch.yml`): four schedule
slots per hour with a freshness guard that skips the fetch while the committed
data is under 50 minutes old, so the dashboard stays roughly hourly even
though GitHub often delays or drops scheduled runs. Each refresh commits the
new `data/data.json` and `og.png`, and GitHub Pages redeploys from `main`.
The workflow can also be run on demand from the Actions tab
(`workflow_dispatch`).

## Endpoints used (all public, no key)

- `/api/market/stats?chainId=…`
- `/api/stats/breakdowns?chainId=…`
- `/api/stats/platform-time-series?chainId=…&range=7d|30d|90d|all&bucket=day|week`
- `/api/stats/activity-heatmap?chainId=…&range=30d&dimension=hourOfWeek|mode`
- `/api/stats/activity-feed?chainId=…&limit=50`
- `/api/tasks?chainId=…&sort=newest&limit=100` (paginated, full list — used to
  compute distinct posters per week)

Amounts are in smallest units: 1,000,000 units = $1.

## Development

No build step: static HTML/CSS/vanilla JS plus one Python fetch script.

```sh
python3 scripts/fetch.py   # fetch data -> data/data.json + og.png
python3 -m http.server --directory . 8000   # preview at http://localhost:8000
python3 -m unittest discover -s tests -v    # tests, no network needed
```

CI (`.github/workflows/ci.yml`) compiles the Python sources, runs the tests,
and validates the committed data snapshot on every push and pull request.
See [CONTRIBUTING.md](CONTRIBUTING.md) for the ground rules.

## Deploy (one command)

```sh
./deploy.sh
```

That creates the public repo `backburner036-prog/taskmarket-visualizer` (if it
does not exist yet), pushes, and enables GitHub Pages. Or manually:

```sh
python3 scripts/fetch.py   # fetch data -> data/data.json + og.png
python3 -m http.server --directory . 8000   # preview at http://localhost:8000
```

## Rules

Read-only. No wallet connection, no analytics or tracking, no names attached
to wallet addresses, no invented numbers. Made for a paid Taskmarket bounty
(TSK-BRK611AN); this is not an official Taskmarket product.

Design follows the Taskmarket brand kit (ground `#12100E`, magenta `#E74079`,
Instrument Serif / Inter Tight / Departure Mono, self-hosted in `fonts/`).
The mark is Taskmarket's own, used per the kit for bounty entries.

## Licence

MIT — see `LICENSE`.

## Sponsors

Sponsored by [Sandcovery](https://www.sandcovery.com).


<a href="https://leaflow.net/">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://leaflow.net/badges/sponsored-en-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="https://leaflow.net/badges/sponsored-en-light.svg" />
    <img alt="Sponsored by Leaflow" src="https://leaflow.net/badges/sponsored-en-light.svg" />
  </picture>
</a>

**Docs:** [Troubleshooting](docs/TROUBLESHOOTING.md)
