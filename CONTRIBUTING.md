# Contributing

Thanks for looking. This is a small, dependency-light project: static
HTML/CSS/vanilla JS plus one Python fetch script. There is no build step.

## Run it locally

```sh
python3 scripts/fetch.py            # fetch fresh data -> data/data.json + og.png
python3 -m http.server --directory . 8000
# open http://localhost:8000
```

`scripts/fetch.py` needs `curl` and, for the share image, Pillow
(`pip install pillow`). The share image is optional — the fetch still
succeeds without it.

## Run the tests

```sh
python3 -m unittest discover -s tests -v
```

Tests need no network. They cover the fetch helpers, the shape of the
committed `data/data.json` snapshot that `app.js` renders, and the repo
basics (MIT licence, sponsor credit in the README).

## Ground rules

- **Read-only.** No wallet connection, no analytics or tracking, no names
  attached to wallet addresses.
- **No invented numbers.** Every figure on the page must come from the
  public Taskmarket API (`https://api.taskmarket.dev`) or be computed from
  it in `scripts/fetch.py`, with the method noted on the page.
- **The page never calls the API.** The API blocks cross-origin browser
  requests, so data is fetched server-side by GitHub Actions and committed
  as `data/data.json`. Keep it that way.
- Keep the design in the Taskmarket brand kit already in `styles.css` and
  `fonts/`; no new external requests at runtime.

## Pull requests

- One change per PR, with a short note on what it does and how you tested it.
- If you touch `scripts/fetch.py`, run the tests and a local fetch, and say
  so in the PR.
- Data-only commits are made by the scheduled workflow; please do not commit
  refreshed `data/data.json` by hand unless you are fixing the fetch itself.
