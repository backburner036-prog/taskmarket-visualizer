# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

Data-only refresh commits (`data: hourly refresh …`) are not listed.

## [Unreleased] — 2027-01-01

### Added

- Responsive HP (mobile 390×844) and desktop polish in `styles.css`: thumb-friendly
  40px min-height nav links, filter controls, and section permalinks, tighter mobile
  hero/card spacing, smooth touch horizontal scrolling on the heatmap and Open Tasks
  table, and `overflow-x: clip` horizontal overflow guard (AKAS).
- SEO metadata in `index.html`: canonical URL, author, robots, complete Open
  Graph and Twitter card fields, and schema.org JSON-LD, covered by
  `tests/test_seo.py` together with `robots.txt` and `sitemap.xml`.
- Runnable Python stdlib examples in `examples/` (`market_summary.py`,
  `open_tasks_cli.py`, `poster_concentration.py`, `offline_demo.py`) plus
  `examples/README.md`, verified CLI commands in `README.md`, unit/CLI tests in
  `tests/test_examples.py`, and CI lint/compile coverage for `examples/` (AKAS).
- Ruff lint/format configuration (`pyproject.toml`) and CI check (`665f1f0`).
- Additional unit tests covering `scripts/fetch.py` edge cases, retry backoff,
  and `scripts/make_og.py` font cache (`fb4a5f3`), plus accessibility tests
  (`tests/test_a11y.py`) (`efc2e55`).
- README onboarding: "What is Taskmarket?", "Note to AI agents", and a
  getting-started guide for humans and agents (#13, #14; commits `66aeaca`,
  `0977df8`), plus aligned README badges (`1820cbe`).
- Unit tests covering `scripts/fetch.py` `main()` guards and `scripts/make_og.py`
  Open Graph image generation (#12, commits `6020883`, `5fcd13d`).
- SonarQube Cloud scan workflow (`.github/workflows/sonar.yml`),
  `sonar-project.properties`, main-branch analysis, test coverage reporting,
  and README quality badge (#6, #7, #8, #11; commits `2212ed7`, `7f8583d`,
  `9c18563`, `ba6f47c`).
- `docs/TROUBLESHOOTING.md` linked from `README.md` (#5, commits `7ac8930`,
  `5447417`).
- `AGENTS.md` (instructions and analytics guardrails for AI agents and bots:
  no session replay, no autocapture) and `FAQ.md` (explaining Sentry and
  PostHog); README links `FAQ.md`, `AGENTS.md`, and `CHANGELOG.md` under Docs
  (#3, #4; commits `35a130f`, `584d682`, `fd33d5e`, `6f3ab6f`, `52578ff`).
- Sentry error monitoring (sponsored plan) and PostHog analytics with session
  replay disabled (`b6706e9`, `bccac96`).
- Leaflow sponsorship badge, Sandcovery sponsorship notice, sponsor CTA, and
  standardized README badges with AKAS credit (`f344328`, `d2e04e4`, `c33e2a3`,
  `ff25785`).
- `RELEASE_NOTES.md` summarizing v1.0.0 and post-v1.0.0 changes from git
  history.

### Fixed

- Neutralized CSV formula injection (`=`, `+`, `-`, `@`, tab, CR) in `app.js`
  exports, guarded empty time-series and zero-denominator breakdowns, aligned
  `index.html` Methods copy with the PostHog/Sentry telemetry scripts, and
  added `node --check app.js` to CI.
- Accessibility improvements (`index.html`, `styles.css`, `app.js`): labels,
  color contrast, keyboard focus indicators, and zoom reflow (`efc2e55`).
- Updated `actions/checkout` to `v7` in `.github/workflows/sonar.yml`
  (`f6a1312`).
- Isolated downloaded fonts in `scripts/make_og.py` into a private temporary
  directory that is cleaned up on exit (#9, commits `9ed1a5e`, `a562532`).
- Fixed identical-expression assertion in `tests/test_make_og.py` (#10, commit
  `20e7019`).

## [1.0.0] — 2026-12-29

First tagged release. The dashboard has been live since November 2026; this
release marks the point where the repository gained the full open-source
setup around it.

### Added

- Open-task explorer: the 100 newest open tasks with search, mode filter,
  reward/date sorting, and CSV export of the filtered view, plus a summary
  CSV export.
- Stale-data banner when the committed snapshot is more than two hours old.
- CI workflow: Python compile check, unit tests, and data-snapshot
  validation on every push and pull request.
- Unit tests for the fetch helpers, the committed snapshot shape, and the
  partial-fetch guards.
- README screenshot and status badges; repository homepage and topics.
- `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, issue and pull
  request templates, Dependabot for GitHub Actions, and a GitHub Sponsors
  funding file.
- `robots.txt` and `sitemap.xml` for the GitHub Pages site.

### Changed

- Refresh schedule: four GitHub Actions slots per hour with a freshness
  guard, after the single hourly slot was repeatedly delayed or dropped
  (observed gaps of 4–11.5 hours).
- README and in-page methods text updated to describe the refresh as it
  actually runs today.

### Fixed

- A rate-limited (HTTP 429) Taskmarket API response could be treated as an
  empty page, truncating pagination and overwriting a full data snapshot
  with a partial one. Error payloads are now detected and retried, the
  tasks page shape is validated, and the fetch aborts without writing when
  the fetched task count drops below half of the committed snapshot.

## [0.1.0] — 2026-11-25

- Initial public dashboard: headline numbers, money flow, time series,
  mode/status breakdowns, poster concentration, activity heatmap, live
  feed, and newest open tasks for Tempo (4217, OUSD) and Base (8453, USDC),
  fetched server-side from `api.taskmarket.dev` and hosted on GitHub Pages.
  Built for the paid Taskmarket bounty TSK-BRK611AN; not an official
  Taskmarket product.

[1.0.0]: https://github.com/backburner036-prog/taskmarket-visualizer/releases/tag/v1.0.0
[0.1.0]: https://github.com/backburner036-prog/taskmarket-visualizer/commits/main
