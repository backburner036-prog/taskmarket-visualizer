#!/usr/bin/env python3
"""Fetch Taskmarket market data server-side and write static data/data.json.

All numbers come from https://api.taskmarket.dev (public, no key).
Run hourly via GitHub Actions (.github/workflows/fetch.yml) or locally:
    python3 scripts/fetch.py
Amounts from the API are in smallest units (1e6 units = $1 / 1 OUSD / 1 USDC).
"""

import json
import os
import subprocess
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from urllib.parse import quote

BASE = "https://api.taskmarket.dev"
CHAINS = {
    "4217": {"name": "Tempo", "currency": "OUSD"},
    "8453": {"name": "Base", "currency": "USDC"},
}
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "data.json")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def is_error_payload(payload):
    """True for API error bodies (e.g. 429 rate limit) returned with HTTP 200
    or a non-2xx status curl does not flag. Such a body must never be treated
    as data: silently accepting one truncated the task list and overwrote a
    good snapshot with a partial one on 2026-12-28."""
    return (
        isinstance(payload, dict)
        and ("error" in payload or payload.get("code") == "TOO_MANY_REQUESTS")
        and "tasks" not in payload
        and "items" not in payload
    )


def should_abort(new_total, previous_total):
    """Refuse to replace a full snapshot with a drastically smaller one.
    The task list is cumulative, so a >50% drop means a partial fetch
    (rate limit, truncated pagination), not a shrinking market."""
    return previous_total > 0 and new_total < previous_total * 0.5


def get(path):
    """Fetch via curl (urllib hits RemoteDisconnected/IncompleteRead on this API)."""
    url = BASE + path
    last = None
    for attempt in range(4):
        try:
            out = subprocess.run(
                [
                    "curl",
                    "-sS",
                    "--max-time",
                    "60",
                    "-A",
                    "taskmarket-visualizer/1.0",
                    url,
                ],
                capture_output=True,
                text=True,
                timeout=90,
                check=True,
            )
            payload = json.loads(out.stdout)
            if is_error_payload(payload):
                err = payload.get("message") or payload.get("code")
                raise RuntimeError(f"API error payload: {err}")
            return payload
        except Exception as e:
            last = e
            print(f"retry {attempt + 1}/4 {path}: {e}", file=sys.stderr)
            time.sleep(5 * (2**attempt))
    raise last


def to_usd(v):
    try:
        return int(v) / 1_000_000
    except (TypeError, ValueError):
        return 0


def week_key(iso):
    dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    iso_year, iso_week, _ = dt.isocalendar()
    return f"{iso_year}-W{iso_week:02d}"


TIME_SERIES_RANGES = (
    ("7d", "day"),
    ("30d", "day"),
    ("90d", "day"),
    ("all", "week"),
)
WEEKDAYS = (
    "Sunday",
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
)
ENDPOINTS = [
    "/api/market/stats?chainId=…",
    "/api/stats/breakdowns?chainId=…",
    "/api/stats/platform-time-series?chainId=…&range=7d|30d|90d|all&bucket=day|week",
    "/api/stats/activity-heatmap?chainId=…&range=30d&dimension=hourOfWeek|mode",
    "/api/stats/activity-feed?chainId=…&limit=50",
    "/api/tasks?chainId=…&sort=newest&limit=100 (paginated, all tasks)",
]


def _fetch_chain_stats(cid, meta):
    chain = {"name": meta["name"], "currency": meta["currency"], "chainId": int(cid)}
    chain["marketStats"] = get(f"/api/market/stats?chainId={cid}")
    chain["breakdowns"] = get(f"/api/stats/breakdowns?chainId={cid}")
    chain["timeSeries"] = {
        rng: get(
            f"/api/stats/platform-time-series?chainId={cid}&range={rng}&bucket={bucket}"
        )
        for rng, bucket in TIME_SERIES_RANGES
    }
    chain["heatmapHourOfWeek"] = get(
        f"/api/stats/activity-heatmap?chainId={cid}&range=30d&dimension=hourOfWeek"
    )
    chain["heatmapMode"] = get(
        f"/api/stats/activity-heatmap?chainId={cid}&range=30d&dimension=mode"
    )
    chain["activityFeed"] = get(f"/api/stats/activity-feed?chainId={cid}&limit=50")
    return chain


def _fetch_chain_tasks(cid, all_tasks):
    """Paginate /api/tasks for one chain, deduplicating into all_tasks by id."""
    cursor = None
    fetched = 0
    while True:
        path = f"/api/tasks?chainId={cid}&sort=newest&limit=100"
        if cursor:
            path += f"&cursor={quote(str(cursor), safe='')}"
        page = get(path)
        if not isinstance(page, dict) or "tasks" not in page:
            raise RuntimeError(
                f"unexpected /api/tasks payload for chain {cid}: {str(page)[:200]}"
            )
        for task in page.get("tasks", []):
            fetched += 1
            if task["id"] not in all_tasks:
                all_tasks[task["id"]] = task
        cursor = page.get("nextCursor")
        if not page.get("hasMore") or not cursor:
            break
    print(f"chain {cid}: {fetched} tasks fetched", file=sys.stderr)
    return fetched


def _compute_poster_metrics(tasks):
    per_week = defaultdict(set)
    poster_counts = Counter()
    for task in tasks:
        per_week[week_key(task["createdAt"])].add(task["requester"])
        poster_counts[task["requester"]] += 1
    total_tasks = len(tasks)
    top1_share = (
        (poster_counts.most_common(1)[0][1] / total_tasks) if total_tasks else 0
    )
    top10_share = (
        sum(n for _, n in poster_counts.most_common(10)) / total_tasks
        if total_tasks
        else 0
    )
    return {
        "distinctPosters": len(poster_counts),
        "postersPerWeek": [
            {"week": w, "distinctPosters": len(s)} for w, s in sorted(per_week.items())
        ][-26:],
        "topPosters": [
            {"requester": a, "tasks": n} for a, n in poster_counts.most_common(10)
        ],
        "top1Share": round(top1_share, 4),
        "top10Share": round(top10_share, 4),
        "oneTaskPosters": sum(1 for n in poster_counts.values() if n == 1),
    }


def _compute_30d_flow(ts30):
    buckets = list(ts30.values()) if isinstance(ts30, dict) else ts30
    buckets = [b for b in buckets if isinstance(b, dict)]
    put_up = sum(to_usd(b.get("rewardVolume", 0)) for b in buckets)
    paid = sum(to_usd(b.get("paidVolume", 0)) for b in buckets)
    return {
        "putUp30d": round(put_up, 2),
        "paid30d": round(paid, 2),
        "payoutRatio30d": round(paid / put_up, 4) if put_up else 0,
        "created30d": sum(b.get("tasksCreated", 0) for b in buckets),
        "completed30d": sum(b.get("completedTasks", 0) for b in buckets),
        "settlements30d": sum(b.get("settlements", 0) for b in buckets),
    }


def _compute_heatmap_summary(heatmap):
    cells = heatmap.get("cells", [])
    peak = max(cells, key=lambda c: c["count"]) if cells else None
    by_day = Counter()
    by_hour = Counter()
    for cell in cells:
        by_day[int(cell["row"])] += cell["count"]
        by_hour[int(cell["col"])] += cell["count"]
    return {
        "busiestDay": WEEKDAYS[max(by_day, key=by_day.get)] if by_day else None,
        "busiestHourUtc": max(by_hour, key=by_hour.get) if by_hour else None,
        "peakCell": (
            {
                "day": WEEKDAYS[int(peak["row"])],
                "hourUtc": int(peak["col"]),
                "count": peak["count"],
            }
            if peak
            else None
        ),
    }


def _build_newest_open(tasks, limit=100):
    open_tasks = sorted(
        [t for t in tasks if t.get("status") == "open"],
        key=lambda t: t["createdAt"],
        reverse=True,
    )[:limit]
    return [
        {
            "referenceCode": t.get("referenceCode"),
            "mode": t.get("mode"),
            "rewardUsd": to_usd(t.get("reward", 0)),
            "createdAt": t.get("createdAt"),
            "requester": t.get("requester"),
            "chainId": t.get("chainId"),
            "title": (t.get("description") or "").split("\n")[0][:120],
        }
        for t in open_tasks
    ]


def _build_tasks_index(tasks):
    return [
        {
            "id": t["id"],
            "requester": t.get("requester"),
            "createdAt": t.get("createdAt"),
            "status": t.get("status"),
            "mode": t.get("mode"),
            "chainId": t.get("chainId"),
        }
        for t in sorted(tasks, key=lambda t: t.get("createdAt") or "")
    ]


def _read_previous_total(path):
    try:
        with open(path) as f:
            return json.load(f).get("combined", {}).get("totalTasks", 0)
    except Exception:
        return 0


def main():
    fetched_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    data = {"fetchedAt": fetched_at, "source": BASE, "chains": {}, "combined": {}}
    all_tasks = {}  # id -> task (deduped across chains)

    for cid, meta in CHAINS.items():
        chain = _fetch_chain_stats(cid, meta)
        data["chains"][cid] = chain
        chain["tasksFetched"] = _fetch_chain_tasks(cid, all_tasks)

    tasks = list(all_tasks.values())
    total_tasks = len(tasks)
    print(f"distinct tasks: {total_tasks}", file=sys.stderr)
    task_dates = [t["createdAt"] for t in tasks if t.get("createdAt")]

    tempo = data["chains"]["4217"]
    breakdown_total = sum(s["count"] for s in tempo["breakdowns"]["status"])
    status = {s["status"]: s["count"] for s in tempo["breakdowns"]["status"]}
    mode = {m["mode"]: m["count"] for m in tempo["breakdowns"]["mode"]}
    completed = status.get("completed", 0)
    died = status.get("cancelled", 0) + status.get("expired", 0)
    decided = completed + died

    data["combined"] = {
        "totalTasks": total_tasks,
        # Minimal task index so every computed poster figure can be reproduced
        # from this file alone (id, requester, createdAt, status, mode, chainId).
        "tasksIndex": _build_tasks_index(tasks),
        "tasksReturnedTempo": tempo["tasksFetched"],
        "tasksReturnedBase": data["chains"]["8453"]["tasksFetched"],
        "tasksDateMin": min(task_dates) if task_dates else None,
        "tasksDateMax": max(task_dates) if task_dates else None,
        "breakdownTotalTasks": breakdown_total,
        **_compute_poster_metrics(tasks),
        "status": status,
        "mode": mode,
        "completed": completed,
        "died": died,
        "decided": decided,
        "diedShareOfDecided": round(died / decided, 4) if decided else 0,
        **_compute_30d_flow(tempo["timeSeries"]["30d"]),
        "activeAgents7d": tempo["marketStats"].get("activeAgents7d"),
        **_compute_heatmap_summary(tempo["heatmapHourOfWeek"]),
        "newestOpen": _build_newest_open(tasks),
    }
    data["endpoints"] = list(ENDPOINTS)
    date_span = f"{min(task_dates)[:10]} to {max(task_dates)[:10]}"
    data["notes"] = (
        "Amounts in smallest units (1e6 = $1). Breakdowns and time series returned by "
        "the API are identical for chainId 4217 and 8453 at fetch time; per-chain "
        "headline numbers that do differ (paidWorkers, activeWallets) are shown per "
        "chain. Distinct posters per week are computed from the tasks returned by the "
        "paginated /api/tasks list, deduplicated by task id across chains "
        f"({total_tasks} distinct tasks, {date_span}). "
        f"The list endpoint returns fewer tasks than the breakdown total "
        f"({breakdown_total}), so poster figures cover the tasks the list endpoint "
        "returns, not every task ever. No names are attached to addresses."
    )

    # Never overwrite a full snapshot with a partial one (rate limits have
    # truncated pagination before). Failing the workflow keeps the last good
    # data live and the dashboard's stale banner tells visitors it is old.
    previous_total = _read_previous_total(OUT)
    if should_abort(total_tasks, previous_total):
        print(
            f"ABORT: fetched {total_tasks} distinct tasks vs {previous_total} "
            f"in the committed snapshot; keeping the old data.",
            file=sys.stderr,
        )
        sys.exit(1)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, separators=(",", ":"))
    print(
        f"wrote {OUT} ({os.path.getsize(OUT)} bytes) fetchedAt={fetched_at}",
        file=sys.stderr,
    )

    # Share image with live numbers (regenerated every fetch).
    try:
        import make_og

        make_og.build(data)
    except Exception as e:  # share image must never break the data fetch
        print(f"og image skipped: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
