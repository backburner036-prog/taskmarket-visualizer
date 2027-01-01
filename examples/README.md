# Runnable Examples & Offline Demos

Built by AKAS — Aksara Labs (https://aksaralabs.xyz).

All examples below use **Python 3.10+ stdlib only** (no third-party packages,
no API keys, no wallet connection) and run offline against the committed
`data/data.json` snapshot.

## 1. Cross-chain market summary (`examples/market_summary.py`)

Prints headline metrics for Tempo (chainId 4217, OUSD), Base (chainId 8453,
USDC), and combined totals, plus mode and status breakdowns.

```sh
python3 examples/market_summary.py
python3 examples/market_summary.py --chain base
python3 examples/market_summary.py --json
```

## 2. Open-task explorer CLI (`examples/open_tasks_cli.py`)

Filters, sorts, and exports `combined.newestOpen` as a table, JSON, or CSV.

```sh
python3 examples/open_tasks_cli.py --limit 10
python3 examples/open_tasks_cli.py --mode bounty --min-reward 1 --sort reward
python3 examples/open_tasks_cli.py --chain base --format csv --limit 5
python3 examples/open_tasks_cli.py --query "agent" --format json
```

## 3. Poster concentration & weekly trend (`examples/poster_concentration.py`)

Analyzes poster concentration (top-1, top-10, one-task poster share) and draws
an ASCII bar chart of weekly distinct posters. Wallet addresses are truncated
with no names attached.

```sh
python3 examples/poster_concentration.py
python3 examples/poster_concentration.py --weeks 8 --top 5
python3 examples/poster_concentration.py --json
```

## 4. Local offline dashboard server & smoke check (`examples/offline_demo.py`)

Serves the static dashboard (`index.html`, `app.js`, `styles.css`,
`data/data.json`) locally or runs a self-verifying HTTP smoke check.

```sh
python3 examples/offline_demo.py --check
python3 examples/offline_demo.py --check --json
python3 examples/offline_demo.py --port 8000
```
