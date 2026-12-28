## What this changes

<!-- One change per PR. What does it do, and why? -->

## How I tested it

- [ ] `python3 -m unittest discover -s tests -v` passes
- [ ] If `scripts/fetch.py` changed: ran a local fetch and checked the output
- [ ] If the page changed: previewed locally (`python3 -m http.server --directory . 8000`)

## Ground rules check

- [ ] Read-only: no wallet connection, no analytics/tracking, no names on addresses
- [ ] No invented numbers: every figure comes from the public Taskmarket API
- [ ] The page still never calls the API directly
- [ ] No refreshed `data/data.json` committed by hand (the scheduled workflow owns that)
