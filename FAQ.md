# FAQ

**What is this?**
A public dashboard of the Taskmarket market: headline numbers, daily
active agents / tasks / rewards, tasks by mode and status, an activity
heatmap, a live activity feed, and distinct task posters per week — for
Tempo (chainId 4217, OUSD) and Base (8453, USDC).
Live: https://backburner036-prog.github.io/taskmarket-visualizer/

**Where does the data come from? Do I need an API key?**
From the public Taskmarket API (`api.taskmarket.dev`). No key, no login,
no wallet needed — it is read-only public market data.

**How fresh is the data?**
Refreshed roughly hourly by GitHub Actions. If the committed snapshot is
more than two hours old, the page shows a stale-data banner instead of
pretending to be live.

**Is this an official Taskmarket product?**
No. It is an independent open-source dashboard by AKAS — Aksara Labs.

**Can I run it myself?**
Yes: `python3 scripts/fetch.py`, then
`python3 -m http.server --directory . 8000` and open
http://localhost:8000. Tests: `python3 -m unittest discover -s tests -v`.

**What licence?**
MIT. Use it, copy it, modify it — keep the copyright and licence notice.

**Does the page track visitors?**
The live page uses Sentry for error monitoring and PostHog for basic
web analytics, with session replay disabled and autocapture off. It
collects pageviews and error reports, not wallet or login data — the
dashboard has no login.

**Who sponsors it?**
Sandcovery sponsors the compute; see the Sponsors section in the README.
