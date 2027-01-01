#!/usr/bin/env python3
"""Print a cross-chain market summary from the committed Taskmarket snapshot.

Read-only, offline, Python stdlib only. Built by AKAS (Aksara Labs).

Usage:
    python3 examples/market_summary.py
    python3 examples/market_summary.py --chain base
    python3 examples/market_summary.py --json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

DEFAULT_DATA = Path(__file__).resolve().parent.parent / "data" / "data.json"
CHAIN_ALIASES = {
    "all": "all",
    "4217": "4217",
    "tempo": "4217",
    "8453": "8453",
    "base": "8453",
}


def load_snapshot(path: Path) -> dict[str, Any]:
    """Load and validate the minimal top-level snapshot shape."""
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError(f"cannot read snapshot {path}: {exc}") from exc
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in {path}: {exc}") from exc
    if not isinstance(data, dict) or "chains" not in data or "combined" not in data:
        raise ValueError(f"snapshot {path} is missing required keys (chains, combined)")
    return data


def build_summary(data: dict[str, Any], chain_filter: str = "all") -> dict[str, Any]:
    """Extract a normalized summary dict for the requested chain filter."""
    chains_raw = data.get("chains", {})
    combined = data.get("combined", {})

    selected_ids = (
        sorted(chains_raw.keys())
        if chain_filter == "all"
        else [cid for cid in (chain_filter,) if cid in chains_raw]
    )

    chains_out: dict[str, Any] = {}
    for cid in selected_ids:
        entry = chains_raw[cid]
        stats = entry.get("marketStats") or {}
        chains_out[cid] = {
            "name": entry.get("name", cid),
            "currency": entry.get("currency", "USD"),
            "chainId": entry.get("chainId", cid),
            "tasksFetched": entry.get("tasksFetched", 0),
            "registeredWorkers": stats.get("registeredWorkers", 0),
            "activeWorkers7d": stats.get("activeWorkers7d", 0),
            "activeAgents7d": stats.get("activeAgents7d", 0),
            "openTasks": stats.get("openTasks", 0),
            "paidWorkers": stats.get("paidWorkers", 0),
            "activeWallets": stats.get("activeWallets", 0),
        }

    peak = combined.get("peakCell") or {}
    return {
        "fetchedAt": data.get("fetchedAt", "unknown"),
        "source": data.get("source", ""),
        "chainFilter": chain_filter,
        "chains": chains_out,
        "combined": {
            "totalTasks": combined.get("totalTasks", 0),
            "distinctPosters": combined.get("distinctPosters", 0),
            "completed": combined.get("completed", 0),
            "died": combined.get("died", 0),
            "decided": combined.get("decided", 0),
            "putUp30d": combined.get("putUp30d", 0.0),
            "paid30d": combined.get("paid30d", 0.0),
            "payoutRatio30d": combined.get("payoutRatio30d", 0.0),
            "activeAgents7d": combined.get("activeAgents7d", 0),
            "busiestDay": combined.get("busiestDay", ""),
            "peakCell": {
                "day": peak.get("day", ""),
                "hourUtc": peak.get("hourUtc"),
                "count": peak.get("count", 0),
            },
            "status": combined.get("status") or {},
            "mode": combined.get("mode") or {},
        },
    }


def format_text(summary: dict[str, Any]) -> str:
    """Format the summary dict into a readable plain-text report."""
    lines: list[str] = [
        f"Taskmarket Snapshot ({summary['fetchedAt']})",
        f"Source: {summary['source'] or 'local'}",
        "",
        "Chains:",
    ]
    if not summary["chains"]:
        lines.append("  (no matching chains in snapshot)")
    for cid, c in summary["chains"].items():
        lines.append(
            f"  - {c['name']} (chainId {cid}, {c['currency']}): "
            f"{c['tasksFetched']:,} tasks fetched | "
            f"{c['openTasks']:,} open | "
            f"{c['activeAgents7d']:,} active agents (7d) | "
            f"{c['paidWorkers']:,} paid workers"
        )

    comb = summary["combined"]
    payout_pct = comb["payoutRatio30d"] * 100
    peak = comb["peakCell"]
    peak_str = (
        f"{peak['day']} {peak['hourUtc']:02d}:00 UTC ({peak['count']:,})"
        if peak.get("day") and peak.get("hourUtc") is not None
        else "n/a"
    )

    lines.extend(
        [
            "",
            "Combined Market:",
            f"  Total distinct tasks : {comb['totalTasks']:,}",
            f"  Distinct posters     : {comb['distinctPosters']:,}",
            f"  Completed / Died     : {comb['completed']:,} / {comb['died']:,} "
            f"(decided: {comb['decided']:,})",
            f"  30d put up / paid    : ${comb['putUp30d']:,.2f} / "
            f"${comb['paid30d']:,.2f} ({payout_pct:.1f}% payout ratio)",
            f"  Active agents (7d)   : {comb['activeAgents7d']:,}",
            f"  Peak activity (30d)  : {peak_str}",
        ]
    )

    if comb["mode"]:
        lines.append("")
        lines.append("Tasks by mode:")
        for mode, count in sorted(comb["mode"].items(), key=lambda kv: (-kv[1], kv[0])):
            lines.append(f"  {mode:16s} {count:,}")

    if comb["status"]:
        lines.append("")
        lines.append("Tasks by status:")
        for status, count in sorted(
            comb["status"].items(), key=lambda kv: (-kv[1], kv[0])
        ):
            lines.append(f"  {status:16s} {count:,}")

    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Print a cross-chain Taskmarket market summary from data.json."
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=DEFAULT_DATA,
        help="Path to data.json snapshot (default: data/data.json).",
    )
    parser.add_argument(
        "--chain",
        default="all",
        help="Filter chains: all, 4217/tempo, or 8453/base (default: all).",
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
    chain_key = CHAIN_ALIASES.get(args.chain.lower())
    if chain_key is None:
        print(
            f"error: unknown --chain {args.chain!r} "
            "(expected all, 4217, tempo, 8453, or base)",
            file=sys.stderr,
        )
        return 2
    try:
        data = load_snapshot(args.data)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    summary = build_summary(data, chain_filter=chain_key)
    if args.as_json:
        print(json.dumps(summary, indent=2))
    else:
        print(format_text(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
