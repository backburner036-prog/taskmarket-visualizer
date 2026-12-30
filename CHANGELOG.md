# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

Data-only refresh commits (`data: hourly refresh …`) are not listed.

## [Unreleased] — 2026-12-30

### Added

- `AGENTS.md` (instructions for AI agents and bots) and `FAQ.md`;
  README now links AGENTS.md, FAQ and this changelog under Docs.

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
