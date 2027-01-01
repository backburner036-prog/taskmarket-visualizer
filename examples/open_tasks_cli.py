#!/usr/bin/env python3
"""Filter, sort, and export open Taskmarket tasks from data/data.json.

Read-only, offline, Python stdlib only. Built by AKAS (Aksara Labs).

Usage:
    python3 examples/open_tasks_cli.py --limit 10
    python3 examples/open_tasks_cli.py --mode bounty --min-reward 1 --sort reward
    python3 examples/open_tasks_cli.py --chain base --format csv
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path
from typing import Any

DEFAULT_DATA = Path(__file__).resolve().parent.parent / "data" / "data.json"
CHAIN_NAMES = {4217: "Tempo", 8453: "Base"}
CHAIN_FILTERS = {
    "all": None,
    "4217": 4217,
    "tempo": 4217,
    "8453": 8453,
    "base": 8453,
}


def load_open_tasks(path: Path) -> tuple[str, list[dict[str, Any]]]:
    """Load newestOpen list and fetchedAt timestamp from data.json."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot load snapshot {path}: {exc}") from exc
    if not isinstance(data, dict) or "combined" not in data:
        raise ValueError(f"snapshot {path} is missing required 'combined' object")
    tasks = data["combined"].get("newestOpen")
    if not isinstance(tasks, list):
        raise ValueError(f"snapshot {path} has invalid combined.newestOpen")
    return str(data.get("fetchedAt", "unknown")), tasks


def filter_tasks(
    tasks: list[dict[str, Any]],
    *,
    mode: str | None = None,
    chain_id: int | None = None,
    min_reward: float = 0.0,
    query: str | None = None,
    sort_by: str = "newest",
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Filter and sort open tasks deterministically."""
    mode_lc = mode.lower() if mode else None
    query_lc = query.lower() if query else None

    out: list[dict[str, Any]] = []
    for task in tasks:
        if mode_lc and str(task.get("mode", "")).lower() != mode_lc:
            continue
        if chain_id is not None and task.get("chainId") != chain_id:
            continue
        reward = float(task.get("rewardUsd") or 0.0)
        if reward < min_reward:
            continue
        if query_lc:
            haystack = " ".join(
                [
                    str(task.get("referenceCode", "")),
                    str(task.get("title", "")),
                    str(task.get("mode", "")),
                ]
            ).lower()
            if query_lc not in haystack:
                continue
        out.append(task)

    if sort_by == "reward":
        out.sort(
            key=lambda t: (
                -float(t.get("rewardUsd") or 0.0),
                str(t.get("createdAt", "")),
            )
        )
    else:
        out.sort(key=lambda t: str(t.get("createdAt", "")), reverse=True)

    return out if limit <= 0 else out[:limit]


def _short_title(text: str, width: int = 56) -> str:
    clean = " ".join(text.split())
    return clean if len(clean) <= width else clean[: width - 1] + "…"


def render_table(tasks: list[dict[str, Any]], fetched_at: str) -> str:
    """Render filtered tasks as an aligned plain-text table."""
    lines = [f"Open Tasks (snapshot {fetched_at}, showing {len(tasks)}):"]
    if not tasks:
        lines.append("  (no tasks match the current filters)")
        return "\n".join(lines)

    header = (
        f"{'REF':14s} {'CHAIN':6s} {'MODE':10s} {'REWARD':>9s} {'CREATED':10s}  TITLE"
    )
    lines.append(header)
    lines.append("-" * len(header))
    for task in tasks:
        ref = str(task.get("referenceCode") or "-")[:14]
        cid = task.get("chainId")
        chain = CHAIN_NAMES.get(cid, str(cid or "-"))[:6]
        mode = str(task.get("mode") or "-")[:10]
        reward = f"${float(task.get('rewardUsd') or 0.0):,.2f}"
        created = str(task.get("createdAt") or "")[:10]
        title = _short_title(str(task.get("title") or ""))
        lines.append(
            f"{ref:14s} {chain:6s} {mode:10s} {reward:>9s} {created:10s}  {title}"
        )
    return "\n".join(lines)


def render_csv(tasks: list[dict[str, Any]]) -> str:
    """Render filtered tasks as RFC 4180 CSV."""
    buf = io.StringIO()
    fields = [
        "referenceCode",
        "chainId",
        "chain",
        "mode",
        "rewardUsd",
        "createdAt",
        "title",
    ]
    writer = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for task in tasks:
        cid = task.get("chainId")
        writer.writerow(
            {
                "referenceCode": task.get("referenceCode", ""),
                "chainId": cid if cid is not None else "",
                "chain": CHAIN_NAMES.get(cid, str(cid or "")),
                "mode": task.get("mode", ""),
                "rewardUsd": task.get("rewardUsd", 0),
                "createdAt": task.get("createdAt", ""),
                "title": task.get("title", ""),
            }
        )
    return buf.getvalue().rstrip("\n")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Filter, sort, and export open Taskmarket tasks from data.json."
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=DEFAULT_DATA,
        help="Path to data.json snapshot (default: data/data.json).",
    )
    parser.add_argument(
        "--mode",
        default=None,
        help="Filter by task mode (e.g. bounty, auction, claim, campaign).",
    )
    parser.add_argument(
        "--chain",
        default="all",
        help="Filter by chain: all, 4217/tempo, or 8453/base (default: all).",
    )
    parser.add_argument(
        "--min-reward",
        type=float,
        default=0.0,
        help="Minimum reward in USD (default: 0).",
    )
    parser.add_argument(
        "--query",
        default=None,
        help="Case-insensitive substring match against reference code, mode, or title.",
    )
    parser.add_argument(
        "--sort",
        choices=("newest", "reward"),
        default="newest",
        help="Sort order: newest or reward (default: newest).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Maximum rows to show; 0 shows all matches (default: 10).",
    )
    parser.add_argument(
        "--format",
        choices=("table", "json", "csv"),
        default="table",
        dest="output_format",
        help="Output format: table, json, or csv (default: table).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    chain_key = args.chain.lower()
    if chain_key not in CHAIN_FILTERS:
        print(
            f"error: unknown --chain {args.chain!r} "
            "(expected all, 4217, tempo, 8453, or base)",
            file=sys.stderr,
        )
        return 2
    if args.min_reward < 0:
        print("error: --min-reward must be >= 0", file=sys.stderr)
        return 2

    try:
        fetched_at, tasks = load_open_tasks(args.data)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    filtered = filter_tasks(
        tasks,
        mode=args.mode,
        chain_id=CHAIN_FILTERS[chain_key],
        min_reward=args.min_reward,
        query=args.query,
        sort_by=args.sort,
        limit=args.limit,
    )

    if args.output_format == "json":
        print(
            json.dumps(
                {"fetchedAt": fetched_at, "count": len(filtered), "tasks": filtered},
                indent=2,
            )
        )
    elif args.output_format == "csv":
        print(render_csv(filtered))
    else:
        print(render_table(filtered, fetched_at))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
