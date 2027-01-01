"""End-to-end tests for scripts/fetch.py main() and get() with a mocked API.

The hourly data bot is only as trustworthy as these guards: pagination must
collect every page, tasks duplicated across chains must count once, a
partial fetch must never overwrite a full snapshot, and a broken share
image must never break the data write. No network access is required.
"""

import json
import os
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import fetch  # noqa: E402


def task(
    tid,
    requester,
    created,
    status="open",
    mode="bounty",
    chain=4217,
    reward=2_500_000,
    description="Title line\nbody",
):
    return {
        "id": tid,
        "requester": requester,
        "createdAt": created,
        "status": status,
        "mode": mode,
        "chainId": chain,
        "reward": reward,
        "description": description,
        "referenceCode": f"REF-{tid}",
    }


def fake_api(tasks_by_chain):
    """Return a fetch.get stand-in serving synthetic API payloads."""
    calls = []

    def get(path):
        calls.append(path)
        if path.startswith("/api/market/stats"):
            return {"activeAgents7d": 7, "openTasks": 3, "registeredWorkers": 11}
        if path.startswith("/api/stats/breakdowns"):
            return {
                "status": [
                    {"status": "completed", "count": 4},
                    {"status": "cancelled", "count": 1},
                    {"status": "expired", "count": 1},
                    {"status": "open", "count": 3},
                ],
                "mode": [{"mode": "bounty", "count": 9}],
            }
        if "range=30d&bucket=day" in path:
            return [
                {
                    "rewardVolume": 10_000_000,
                    "paidVolume": 4_000_000,
                    "tasksCreated": 5,
                    "completedTasks": 2,
                    "settlements": 2,
                },
                {"rewardVolume": "bad", "paidVolume": None},
                "not-a-bucket",
            ]
        if path.startswith("/api/stats/platform-time-series"):
            return []
        if "dimension=hourOfWeek" in path:
            return {
                "cells": [
                    {"row": 1, "col": 9, "count": 5},
                    {"row": 1, "col": 10, "count": 2},
                    {"row": 3, "col": 9, "count": 4},
                ]
            }
        if path.startswith("/api/stats/activity-heatmap"):
            return {"cells": []}
        if path.startswith("/api/stats/activity-feed"):
            return {"items": []}
        if path.startswith("/api/tasks"):
            chain = "4217" if "chainId=4217" in path else "8453"
            pages = tasks_by_chain[chain]
            if "cursor=" in path:
                cursor = path.split("cursor=", 1)[1]
                return pages[int(cursor)]
            return pages[0]
        raise AssertionError(f"unexpected path {path}")

    get.calls = calls
    return get


class TestMain(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = os.path.join(self.tmp.name, "data", "data.json")
        patcher = mock.patch.object(fetch, "OUT", self.out)
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_main(self, tasks_by_chain, og_module=None):
        get = fake_api(tasks_by_chain)
        modules = {}
        if og_module is not None:
            modules["make_og"] = og_module
        with (
            mock.patch.object(fetch, "get", get),
            mock.patch.dict(sys.modules, modules),
        ):
            fetch.main()
        with open(self.out) as fh:
            return json.load(fh), get

    def test_main_paginates_dedupes_and_computes(self):
        shared = task("a", "poster-1", "2026-12-28T10:00:00Z")
        tasks = {
            "4217": [
                {
                    "tasks": [
                        shared,
                        task(
                            "b", "poster-1", "2026-12-29T10:00:00Z", status="completed"
                        ),
                    ],
                    "hasMore": True,
                    "nextCursor": "1",
                },
                {
                    "tasks": [
                        task("c", "poster-2", "2026-12-30T10:00:00Z", description=None)
                    ],
                    "hasMore": False,
                    "nextCursor": None,
                },
            ],
            # Same task id on Base must not double-count.
            "8453": [
                {
                    "tasks": [
                        dict(shared, chainId=8453),
                        task(
                            "d",
                            "poster-3",
                            "2026-12-30T11:00:00Z",
                            chain=8453,
                            reward=1_000_000,
                        ),
                    ],
                    "hasMore": False,
                    "nextCursor": None,
                },
            ],
        }
        og = types.SimpleNamespace(build=mock.Mock())
        data, get = self.run_main(tasks, og_module=og)

        combined = data["combined"]
        self.assertEqual(combined["totalTasks"], 4)
        self.assertEqual(combined["tasksReturnedTempo"], 3)
        self.assertEqual(combined["tasksReturnedBase"], 2)
        self.assertEqual(combined["distinctPosters"], 3)
        self.assertEqual(
            combined["topPosters"][0], {"requester": "poster-1", "tasks": 2}
        )
        self.assertEqual(combined["top1Share"], 0.5)
        self.assertEqual(combined["oneTaskPosters"], 2)
        self.assertEqual(combined["completed"], 4)
        self.assertEqual(combined["died"], 2)
        self.assertEqual(combined["diedShareOfDecided"], round(2 / 6, 4))
        self.assertEqual(combined["putUp30d"], 10.0)
        self.assertEqual(combined["paid30d"], 4.0)
        self.assertEqual(combined["payoutRatio30d"], 0.4)
        self.assertEqual(combined["created30d"], 5)
        self.assertEqual(combined["busiestDay"], "Monday")
        self.assertEqual(combined["busiestHourUtc"], 9)
        self.assertEqual(
            combined["peakCell"], {"day": "Monday", "hourUtc": 9, "count": 5}
        )
        # Newest open first; title is the first description line only.
        newest = combined["newestOpen"]
        self.assertEqual(
            [r["referenceCode"] for r in newest], ["REF-d", "REF-c", "REF-a"]
        )
        self.assertEqual(newest[2]["title"], "Title line")
        self.assertEqual(newest[1]["title"], "")
        self.assertEqual(newest[0]["rewardUsd"], 1.0)
        # Pagination really followed the cursor, share image was built.
        self.assertTrue(any("cursor=1" in c for c in get.calls))
        og.build.assert_called_once()

    def test_main_aborts_instead_of_overwriting_with_partial(self):
        os.makedirs(os.path.dirname(self.out))
        previous = {"combined": {"totalTasks": 1000}}
        with open(self.out, "w") as fh:
            json.dump(previous, fh)
        tasks = {
            cid: [
                {
                    "tasks": [task("only", "p", "2026-12-30T00:00:00Z")],
                    "hasMore": False,
                    "nextCursor": None,
                }
            ]
            for cid in ("4217", "8453")
        }
        with mock.patch.object(fetch, "get", fake_api(tasks)):
            with self.assertRaises(SystemExit) as ctx:
                fetch.main()
        self.assertEqual(ctx.exception.code, 1)
        with open(self.out) as fh:
            self.assertEqual(json.load(fh), previous)

    def test_main_rejects_unexpected_tasks_payload(self):
        tasks = {cid: [{"nope": True}] for cid in ("4217", "8453")}
        with mock.patch.object(fetch, "get", fake_api(tasks)):
            with self.assertRaises(RuntimeError):
                fetch.main()

    def test_og_failure_never_breaks_the_data_write(self):
        tasks = {
            cid: [
                {
                    "tasks": [task("x", "p", "2026-12-30T00:00:00Z")],
                    "hasMore": False,
                    "nextCursor": None,
                }
            ]
            for cid in ("4217", "8453")
        }
        og = types.SimpleNamespace(
            build=mock.Mock(side_effect=RuntimeError("no fonts"))
        )
        data, _ = self.run_main(tasks, og_module=og)
        self.assertEqual(data["combined"]["totalTasks"], 1)

    def test_main_handles_dict_timeseries_empty_heatmap_and_zero_denominators(self):
        tasks = {
            cid: [
                {
                    "tasks": [task("t1", "p1", "2026-12-30T00:00:00Z")],
                    "hasMore": True,
                    "nextCursor": None,
                }
            ]
            for cid in ("4217", "8453")
        }
        base_get = fake_api(tasks)

        def custom_get(path):
            if "range=30d&bucket=day" in path:
                return {
                    "2026-12-29": {
                        "rewardVolume": 0,
                        "paidVolume": 0,
                        "tasksCreated": 1,
                        "completedTasks": 0,
                        "settlements": 0,
                    },
                    "meta": "ignored",
                }
            if path.startswith("/api/stats/breakdowns"):
                return {
                    "status": [{"status": "open", "count": 1}],
                    "mode": [{"mode": "bounty", "count": 1}],
                }
            if "dimension=hourOfWeek" in path:
                return {"cells": []}
            return base_get(path)

        og = types.SimpleNamespace(build=mock.Mock())
        with (
            mock.patch.object(fetch, "get", custom_get),
            mock.patch.dict(sys.modules, {"make_og": og}),
        ):
            fetch.main()
        with open(self.out) as fh:
            data = json.load(fh)
        combined = data["combined"]
        self.assertEqual(combined["putUp30d"], 0)
        self.assertEqual(combined["paid30d"], 0)
        self.assertEqual(combined["payoutRatio30d"], 0)
        self.assertEqual(combined["created30d"], 1)
        self.assertEqual(combined["decided"], 0)
        self.assertEqual(combined["diedShareOfDecided"], 0)
        self.assertIsNone(combined["busiestDay"])
        self.assertIsNone(combined["busiestHourUtc"])
        self.assertIsNone(combined["peakCell"])

    def test_main_caps_posters_weeks_open_tasks_and_title_length(self):
        # 105 open tasks across 30 distinct weeks + a long first description line.
        from datetime import datetime, timedelta, timezone

        start = datetime(2026, 1, 5, 12, 0, tzinfo=timezone.utc)
        many = []
        for i in range(105):
            created = (start + timedelta(days=i * 2)).isoformat().replace("+00:00", "Z")
            desc = ("A" * 150) + "\nsecond line" if i == 104 else f"Task {i}"
            many.append(
                task(f"id-{i:03d}", f"poster-{i % 12}", created, description=desc)
            )
        tasks = {
            "4217": [{"tasks": many, "hasMore": False, "nextCursor": None}],
            "8453": [{"tasks": [], "hasMore": False, "nextCursor": None}],
        }
        og = types.SimpleNamespace(build=mock.Mock())
        data, _ = self.run_main(tasks, og_module=og)
        combined = data["combined"]
        self.assertEqual(combined["totalTasks"], 105)
        self.assertEqual(len(combined["postersPerWeek"]), 26)
        self.assertEqual(len(combined["newestOpen"]), 100)
        self.assertEqual(combined["newestOpen"][0]["referenceCode"], "REF-id-104")
        self.assertEqual(len(combined["newestOpen"][0]["title"]), 120)
        self.assertEqual(combined["tasksIndex"][0]["id"], "id-000")
        self.assertEqual(combined["tasksIndex"][-1]["id"], "id-104")

    def test_main_recovers_when_previous_snapshot_is_corrupt(self):
        os.makedirs(os.path.dirname(self.out))
        with open(self.out, "w") as fh:
            fh.write("{not valid json")
        tasks = {
            cid: [
                {
                    "tasks": [task("x", "p", "2026-12-30T00:00:00Z")],
                    "hasMore": False,
                    "nextCursor": None,
                }
            ]
            for cid in ("4217", "8453")
        }
        og = types.SimpleNamespace(build=mock.Mock())
        data, _ = self.run_main(tasks, og_module=og)
        self.assertEqual(data["combined"]["totalTasks"], 1)


class TestGet(unittest.TestCase):
    def run_get(self, side_effects):
        calls = []

        def fake_run(cmd, **kwargs):
            calls.append(cmd)
            effect = side_effects[len(calls) - 1]
            if isinstance(effect, Exception):
                raise effect
            return types.SimpleNamespace(stdout=json.dumps(effect))

        with (
            mock.patch.object(fetch.subprocess, "run", fake_run),
            mock.patch.object(fetch.time, "sleep", lambda s: None),
        ):
            return fetch.get("/api/tasks?chainId=4217"), calls

    def test_get_returns_payload(self):
        payload, calls = self.run_get([{"tasks": []}])
        self.assertEqual(payload, {"tasks": []})
        self.assertIn("https://api.taskmarket.dev/api/tasks?chainId=4217", calls[0])

    def test_get_retries_rate_limit_payload_then_succeeds(self):
        payload, calls = self.run_get(
            [
                {"error": "slow down", "code": "TOO_MANY_REQUESTS"},
                {"tasks": [1]},
            ]
        )
        self.assertEqual(payload, {"tasks": [1]})
        self.assertEqual(len(calls), 2)

    def test_get_raises_after_exhausting_retries(self):
        boom = subprocess.CalledProcessError(1, "curl")
        sleeps = []

        def fake_run(cmd, **kwargs):
            raise boom

        with (
            mock.patch.object(fetch.subprocess, "run", fake_run),
            mock.patch.object(fetch.time, "sleep", sleeps.append),
        ):
            with self.assertRaises(subprocess.CalledProcessError):
                fetch.get("/api/tasks?chainId=4217")
        self.assertEqual(sleeps, [5, 10, 20, 40])

    def test_get_retries_invalid_json_then_raises(self):
        def fake_run(cmd, **kwargs):
            return types.SimpleNamespace(stdout="<html>502</html>")

        with (
            mock.patch.object(fetch.subprocess, "run", fake_run),
            mock.patch.object(fetch.time, "sleep", lambda s: None),
        ):
            with self.assertRaises(json.JSONDecodeError):
                fetch.get("/api/tasks?chainId=4217")


if __name__ == "__main__":
    unittest.main()
