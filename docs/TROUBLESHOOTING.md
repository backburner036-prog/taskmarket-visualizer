# Troubleshooting — taskmarket-visualizer

Live Taskmarket market visualizer (Tempo + Base) — data from api.taskmarket.dev, refreshed hourly

## First checks

- Confirm you are on the default branch (`main`) and have the latest changes.
- Read the README setup section end to end before changing code; most failures are a skipped setup step.
- Never paste secrets, tokens, private keys, or `.env` contents into an issue, log, or chat. Redact them first.

## Stack notes

- Python — use a fresh virtual environment and the Python version named in CI/README.
- Static HTML — serve the folder over HTTP instead of opening files directly, so relative assets and fetch calls behave as in production.

## Reproduce CI locally

CI in this repository runs:

```bash
python3 -m compileall -q scripts tests
python3 -m unittest discover -s tests -v
python3 -m json.tool data/data.json > /dev/null
python3 scripts/fetch.py
```

If a check fails locally and in CI with the same output, fix that first. If it only fails in CI, compare versions (runtime, OS, dependency lockfile) between your machine and the workflow file under `.github/workflows/`.

## Repository layout

- `.github`
- `.gitignore`
- `AGENTS.md`
- `CHANGELOG.md`
- `CODE_OF_CONDUCT.md`
- `CONTRIBUTING.md`
- `FAQ.md`
- `LICENSE`
- `README.md`
- `SECURITY.md`
- `app.js`
- `data`
- `deploy.sh`
- `docs`
- `fonts`
- `index.html`
- `mark.png`
- `notes.txt`
- `og.png`
- `robots.txt`
- `scripts`
- `sitemap.xml`
- `styles.css`
- `tests`

## Still stuck?

Open an issue with: what you ran, what you expected, the exact error output (secrets redacted), and your OS/runtime versions. Small, reproducible reports get fixed fastest.

## Documentation

- [README](../README.md)
- [FAQ](../FAQ.md)
- [Agent guide](../AGENTS.md)
- [Changelog](../CHANGELOG.md)
