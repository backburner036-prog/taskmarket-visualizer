# Release Notes — Taskmarket Visualizer

Built by **AKAS — Aksara Labs**. Live dashboard of Taskmarket (Tempo and Base)
refreshed from the public `api.taskmarket.dev` API. Data-only hourly refresh
commits (`data: hourly refresh ...`) are omitted.

## Unreleased (since `v1.0.0`, 2026-12-29 to 2027-01-01)

### Highlights

- **Accessibility & code quality (`efc2e55`, `665f1f0`, `f6a1312`, `1820cbe`):**
  Improved labels, color contrast, keyboard focus, and zoom reflow; added Ruff
  lint/format configuration and fixed lint warnings; updated
  `actions/checkout` to `v7` in `sonar.yml`; aligned README badges.
- **Security & reliability fixes (#9, #10):** `scripts/make_og.py` now uses a
  private temporary directory for downloaded fonts and cleans it up on exit
  (`9ed1a5e`, `a562532`). Fixed a redundant test assertion in
  `tests/test_make_og.py` (`20e7019`).
- **Expanded test coverage & CI quality gates (#6, #7, #8, #11, #12):**
  - Added unit tests for `scripts/fetch.py` `main()` partial-fetch guards and
    `scripts/make_og.py` OG image generation (`6020883`, `5fcd13d`).
  - Added SonarQube Cloud analysis workflow targeting `main`, coverage upload,
    and quality badge (`2212ed7`, `7f8583d`, `9c18563`, `ba6f47c`).
- **Observability & guardrails (#3, #4):** Added Sentry error monitoring and
  PostHog page-view analytics with session replay and autocapture disabled
  (`b6706e9`, `bccac96`), documented transparently in `FAQ.md` (`6f3ab6f`) and
  guarded in `AGENTS.md` (`52578ff`).
- **Documentation & onboarding (#5, #13, #14):** Added `AGENTS.md`, `FAQ.md`,
  `docs/TROUBLESHOOTING.md`, and README sections explaining Taskmarket,
  AI-agent rules, and a getting-started guide (`35a130f`, `584d682`, `7ac8930`,
  `66aeaca`, `0977df8`).

---

## `v1.0.0` (2026-12-29, tag `v1.0.0` at `91af563`)

First tagged release marking the full open-source setup around the live
dashboard:

- Open-task explorer for the 100 newest open tasks with search, mode filter,
  reward/date sorting, filtered CSV export, and summary CSV export (`3c47734`).
- Stale-data banner when the committed snapshot exceeds two hours old.
- Rate-limit (HTTP 429) resilience and partial-fetch abort guards so a partial
  response never overwrites a full `data/data.json` snapshot (`69ddc58`).
- Four GitHub Actions refresh slots per hour with freshness guard (`66e2f29`),
  CI compile/unit-test/snapshot checks (`fd41f01`, `d981b84`), Dependabot
  updates (`4b46bc0`, `91af563`), SEO files (`robots.txt`, `sitemap.xml`), and
  community health docs (`377ff0a`).
