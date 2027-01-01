#!/usr/bin/env python3
"""Analyze poster concentration and weekly distinct-poster trends from data.json.

Read-only, offline, Python stdlib only. Wallet addresses are shown truncated
with no names attached. Built by AKAS (Aksara Labs).

Usage:
    python3 examples/poster_concentration.py
    python3 examples/poster_concentration.py --weeks 8 --top 5
    python3 examples/poster_concentration.py --json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

DEFAULT_DATA = Path(__file__).resolve().parent.parent / "data" / "data.json"


def short_address(address: str) -> str:
    """Truncate a hex address for display without attaching any name."""
    addr = str(address or "")
    if len(addr) <= 12:
        return addr or "unknown"
    return f"{addr[:6]}...{addr[-4:]}"


def analyze_posters(
    data: dict[str, Any], *, weeks: int = 12, top_n: int = 5
) -> dict[str, Any]:
    """Compute poster concentration and weekly distinct-poster statistics."""
    combined = data.get("combined") or {}
    total_tasks = int(combined.get("totalTasks") or 0)
    distinct_posters = int(combined.get("distinctPosters") or 0)
    one_task_posters = int(combined.get("oneTaskPosters") or 0)
    one_task_share = (
        round(one_task_posters / distinct_posters, 4) if distinct_posters > 0 else 0.0
    )

    top_raw = combined.get("topPosters") or []
    top_slice = top_raw if top_n <= 0 else top_raw[:top_n]
    top_posters = [
        {
            "address": short_address(entry.get("requester", "")),
            "tasks": int(entry.get("tasks") or 0),
            "share": (
                round(int(entry.get("tasks") or 0) / total_tasks, 4)
                if total_tasks > 0
                else 0.0
            ),
        }
        for entry in top_slice
    ]

    weekly_raw = combined.get("postersPerWeek") or []
    weekly_slice = weekly_raw if weeks <= 0 else weekly_raw[-weeks:]
    counts = [int(w.get("distinctPosters") or 0) for w in weekly_slice]

    weekly_stats = {
        "weeksShown": len(weekly_slice),
        "min": min(counts) if counts else 0,
        "max": max(counts) if counts else 0,
        "average": round(sum(counts) / len(counts), 2) if counts else 0.0,
        "latest": weekly_slice[-1] if weekly_slice else None,
    }

    return {
        "fetchedAt": data.get("fetchedAt", "unknown"),
        "totalTasks": total_tasks,
        "distinctPosters": distinct_posters,
        "oneTaskPosters": one_task_posters,
        "oneTaskPosterShare": one_task_share,
        "top1Share": float(combined.get("top1Share") or 0.0),
        "top10Share": float(combined.get("top10Share") or 0.0),
        "topPosters": top_posters,
        "weeklyStats": weekly_stats,
        "postersPerWeek": weekly_slice,
    }


def format_report(report: dict[str, Any], bar_width: int = 28) -> str:
    """Format poster concentration stats and ASCII bar chart."""
    lines = [
        f"Poster Concentration Report (snapshot {report['fetchedAt']})",
        f"  Total tasks      : {report['totalTasks']:,}",
        f"  Distinct posters : {report['distinctPosters']:,}",
        f"  One-task posters : {report['oneTaskPosters']:,} "
        f"({report['oneTaskPosterShare'] * 100:.1f}% of posters)",
        f"  Top-1 share      : {report['top1Share'] * 100:.1f}% of tasks",
        f"  Top-10 share     : {report['top10Share'] * 100:.1f}% of tasks",
        "",
        "Top Posters (addresses truncated):",
    ]
    if not report["topPosters"]:
        lines.append("  (none)")
    for idx, entry in enumerate(report["topPosters"], start=1):
        lines.append(
            f"  {idx:2d}. {entry['address']:14s} "
            f"{entry['tasks']:6,d} tasks ({entry['share'] * 100:5.1f}%)"
        )

    ws = report["weeklyStats"]
    lines.extend(
        [
            "",
            f"Weekly Distinct Posters (last {ws['weeksShown']} weeks | "
            f"min {ws['min']} / avg {ws['average']:.1f} / max {ws['max']}):",
        ]
    )
    max_val = max(ws["max"], 1)
    for item in report["postersPerWeek"]:
        week = str(item.get("week", ""))
        val = int(item.get("distinctPosters") or 0)
        filled = max(1, round((val / max_val) * bar_width)) if val > 0 else 0
        bar = "#" * filled
        lines.append(f"  {week:8s} | {bar:{bar_width}s} {val:4d}")

    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Analyze Taskmarket poster concentration and weekly trends."
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=DEFAULT_DATA,
        help="Path to data.json snapshot (default: data/data.json).",
    )
    parser.add_argument(
        "--weeks",
        type=int,
        default=12,
        help="Number of recent weeks to display; 0 shows all (default: 12).",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=5,
        help="Number of top posters to show; 0 shows all (default: 5).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit machine-readable JSON instead of plain text.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.weeks < 0 or args.top < 0:
        print("error: --weeks and --top must be >= 0", file=sys.stderr)
        return 2
    try:
        data = json.loads(args.data.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: cannot load snapshot {args.data}: {exc}", file=sys.stderr)
        return 2
    if not isinstance(data, dict) or "combined" not in data:
        print(
            f"error: snapshot {args.data} is missing required 'combined' object",
            file=sys.stderr,
        )
        return 2

    report = analyze_posters(data, weeks=args.weeks, top_n=args.top)
    if args.as_json:
        print(json.dumps(report, indent=2))
    else:
        print(format_report(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
