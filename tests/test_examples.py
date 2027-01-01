"""Unit and CLI tests for the runnable stdlib examples in examples/."""

from __future__ import annotations

import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES_DIR = ROOT / "examples"
sys.path.insert(0, str(EXAMPLES_DIR))

import market_summary  # noqa: E402
import offline_demo  # noqa: E402
import open_tasks_cli  # noqa: E402
import poster_concentration  # noqa: E402

FIXTURE_SNAPSHOT = {
    "fetchedAt": "2027-01-01T00:00:00Z",
    "source": "https://api.taskmarket.dev",
    "chains": {
        "4217": {
            "name": "Tempo",
            "currency": "OUSD",
            "chainId": 4217,
            "tasksFetched": 120,
            "marketStats": {
                "registeredWorkers": 500,
                "activeWorkers7d": 50,
                "activeAgents7d": 40,
                "openTasks": 4,
                "paidWorkers": 20,
                "activeWallets": 80,
            },
        },
        "8453": {
            "name": "Base",
            "currency": "USDC",
            "chainId": 8453,
            "tasksFetched": 80,
            "marketStats": {
                "registeredWorkers": 500,
                "activeWorkers7d": 50,
                "activeAgents7d": 40,
                "openTasks": 3,
                "paidWorkers": 30,
                "activeWallets": 90,
            },
        },
    },
    "combined": {
        "totalTasks": 200,
        "distinctPosters": 25,
        "oneTaskPosters": 15,
        "top1Share": 0.25,
        "top10Share": 0.80,
        "completed": 150,
        "died": 10,
        "decided": 160,
        "putUp30d": 1000.0,
        "paid30d": 950.0,
        "payoutRatio30d": 0.95,
        "activeAgents7d": 40,
        "busiestDay": "Wednesday",
        "peakCell": {"day": "Wednesday", "hourUtc": 14, "count": 42},
        "status": {"completed": 150, "open": 7, "expired": 10},
        "mode": {"bounty": 140, "auction": 60},
        "topPosters": [
            {
                "requester": "0x111111111111111111111111111111111111aaaa",
                "tasks": 50,
            },
            {
                "requester": "0x222222222222222222222222222222222222bbbb",
                "tasks": 30,
            },
        ],
        "postersPerWeek": [
            {"week": "2026-W50", "distinctPosters": 10},
            {"week": "2026-W51", "distinctPosters": 20},
            {"week": "2026-W52", "distinctPosters": 15},
        ],
        "newestOpen": [
            {
                "referenceCode": "TSK-AAA11111",
                "mode": "bounty",
                "rewardUsd": 5.0,
                "createdAt": "2027-01-01T02:00:00.000Z",
                "requester": "0x111111111111111111111111111111111111aaaa",
                "chainId": 8453,
                "title": "Build an agent benchmark harness",
            },
            {
                "referenceCode": "TSK-BBB22222",
                "mode": "auction",
                "rewardUsd": 25.0,
                "createdAt": "2027-01-01T01:00:00.000Z",
                "requester": "0x222222222222222222222222222222222222bbbb",
                "chainId": 4217,
                "title": "Audit smart contract deployment script",
            },
            {
                "referenceCode": "TSK-CCC33333",
                "mode": "bounty",
                "rewardUsd": 0.5,
                "createdAt": "2027-01-01T03:00:00.000Z",
                "requester": "0x333333333333333333333333333333333333cccc",
                "chainId": 8453,
                "title": "Quick data check for agent leaderboard",
            },
        ],
    },
}


def run_cli(script: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(EXAMPLES_DIR / script), *args],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


class TestMarketSummary(unittest.TestCase):
    def test_build_summary_filters_chain(self) -> None:
        all_summary = market_summary.build_summary(FIXTURE_SNAPSHOT, "all")
        self.assertEqual(sorted(all_summary["chains"].keys()), ["4217", "8453"])

        base_only = market_summary.build_summary(FIXTURE_SNAPSHOT, "8453")
        self.assertEqual(list(base_only["chains"].keys()), ["8453"])
        self.assertEqual(base_only["chains"]["8453"]["currency"], "USDC")

    def test_cli_json_and_text_on_committed_snapshot(self) -> None:
        res_text = run_cli("market_summary.py")
        self.assertEqual(res_text.returncode, 0, res_text.stderr)
        self.assertIn("Taskmarket Snapshot", res_text.stdout)
        self.assertIn("Tempo", res_text.stdout)
        self.assertIn("Base", res_text.stdout)

        res_json = run_cli("market_summary.py", "--chain", "base", "--json")
        self.assertEqual(res_json.returncode, 0, res_json.stderr)
        payload = json.loads(res_json.stdout)
        self.assertEqual(list(payload["chains"].keys()), ["8453"])
        self.assertGreater(payload["combined"]["totalTasks"], 0)

    def test_cli_errors_exit_2_without_traceback(self) -> None:
        bad_chain = run_cli("market_summary.py", "--chain", "polygon")
        self.assertEqual(bad_chain.returncode, 2)
        self.assertNotIn("Traceback", bad_chain.stderr)

        missing = run_cli("market_summary.py", "--data", "/nonexistent/data.json")
        self.assertEqual(missing.returncode, 2)
        self.assertNotIn("Traceback", missing.stderr)

        with tempfile.TemporaryDirectory() as tmp:
            bad_file = Path(tmp) / "bad.json"
            bad_file.write_text("{not json", encoding="utf-8")
            corrupt = run_cli("market_summary.py", "--data", str(bad_file))
            self.assertEqual(corrupt.returncode, 2)
            self.assertNotIn("Traceback", corrupt.stderr)


class TestOpenTasksCli(unittest.TestCase):
    def test_filter_and_sort(self) -> None:
        tasks = FIXTURE_SNAPSHOT["combined"]["newestOpen"]

        bounties = open_tasks_cli.filter_tasks(
            tasks, mode="bounty", min_reward=1.0, sort_by="reward", limit=0
        )
        self.assertEqual([t["referenceCode"] for t in bounties], ["TSK-AAA11111"])

        by_reward = open_tasks_cli.filter_tasks(tasks, sort_by="reward", limit=2)
        self.assertEqual(
            [t["referenceCode"] for t in by_reward],
            ["TSK-BBB22222", "TSK-AAA11111"],
        )

        by_query = open_tasks_cli.filter_tasks(tasks, query="AGENT", sort_by="newest")
        self.assertEqual(
            [t["referenceCode"] for t in by_query],
            ["TSK-CCC33333", "TSK-AAA11111"],
        )

        tempo_only = open_tasks_cli.filter_tasks(tasks, chain_id=4217)
        self.assertEqual([t["referenceCode"] for t in tempo_only], ["TSK-BBB22222"])

    def test_render_csv_and_empty_table(self) -> None:
        csv_text = open_tasks_cli.render_csv(FIXTURE_SNAPSHOT["combined"]["newestOpen"])
        rows = list(csv.DictReader(io.StringIO(csv_text)))
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]["referenceCode"], "TSK-AAA11111")
        self.assertEqual(rows[0]["chain"], "Base")

        empty_table = open_tasks_cli.render_table([], "2027-01-01T00:00:00Z")
        self.assertIn("no tasks match", empty_table)

    def test_cli_formats_on_committed_snapshot(self) -> None:
        res_table = run_cli("open_tasks_cli.py", "--limit", "5")
        self.assertEqual(res_table.returncode, 0, res_table.stderr)
        self.assertIn("Open Tasks", res_table.stdout)

        res_json = run_cli(
            "open_tasks_cli.py",
            "--mode",
            "bounty",
            "--sort",
            "reward",
            "--limit",
            "5",
            "--format",
            "json",
        )
        self.assertEqual(res_json.returncode, 0, res_json.stderr)
        payload = json.loads(res_json.stdout)
        self.assertLessEqual(payload["count"], 5)
        rewards = [t["rewardUsd"] for t in payload["tasks"]]
        self.assertEqual(rewards, sorted(rewards, reverse=True))

        res_csv = run_cli("open_tasks_cli.py", "--chain", "base", "--format", "csv")
        self.assertEqual(res_csv.returncode, 0, res_csv.stderr)
        self.assertTrue(res_csv.stdout.startswith("referenceCode,chainId,chain,"))

    def test_cli_validation_errors(self) -> None:
        bad_chain = run_cli("open_tasks_cli.py", "--chain", "arbitrum")
        self.assertEqual(bad_chain.returncode, 2)
        self.assertNotIn("Traceback", bad_chain.stderr)

        neg_reward = run_cli("open_tasks_cli.py", "--min-reward", "-1")
        self.assertEqual(neg_reward.returncode, 2)
        self.assertNotIn("Traceback", neg_reward.stderr)


class TestPosterConcentration(unittest.TestCase):
    def test_short_address_and_analysis(self) -> None:
        self.assertEqual(
            poster_concentration.short_address(
                "0x111111111111111111111111111111111111aaaa"
            ),
            "0x1111...aaaa",
        )
        self.assertEqual(poster_concentration.short_address("short"), "short")

        report = poster_concentration.analyze_posters(
            FIXTURE_SNAPSHOT, weeks=2, top_n=1
        )
        self.assertEqual(report["oneTaskPosterShare"], 0.6)
        self.assertEqual(len(report["topPosters"]), 1)
        self.assertEqual(report["topPosters"][0]["share"], 0.25)
        self.assertEqual(report["weeklyStats"]["weeksShown"], 2)
        self.assertEqual(report["weeklyStats"]["min"], 15)
        self.assertEqual(report["weeklyStats"]["max"], 20)
        self.assertEqual(report["weeklyStats"]["average"], 17.5)

    def test_cli_on_committed_snapshot(self) -> None:
        res_text = run_cli("poster_concentration.py", "--weeks", "6", "--top", "3")
        self.assertEqual(res_text.returncode, 0, res_text.stderr)
        self.assertIn("Poster Concentration Report", res_text.stdout)
        self.assertIn("Weekly Distinct Posters", res_text.stdout)

        res_json = run_cli("poster_concentration.py", "--weeks", "4", "--json")
        self.assertEqual(res_json.returncode, 0, res_json.stderr)
        payload = json.loads(res_json.stdout)
        self.assertEqual(payload["weeklyStats"]["weeksShown"], 4)
        self.assertGreater(payload["distinctPosters"], 0)

    def test_cli_negative_flags_rejected(self) -> None:
        res = run_cli("poster_concentration.py", "--weeks", "-2")
        self.assertEqual(res.returncode, 2)
        self.assertNotIn("Traceback", res.stderr)


class TestOfflineDemo(unittest.TestCase):
    def test_smoke_check_passes_on_repo_root(self) -> None:
        res = run_cli("offline_demo.py", "--check", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        payload = json.loads(res.stdout)
        self.assertTrue(payload["ok"])
        self.assertEqual(len(payload["checks"]), 4)
        for chk in payload["checks"]:
            self.assertEqual(chk["status"], 200)
            self.assertTrue(chk["ok"])

    def test_smoke_check_fails_on_incomplete_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            report = offline_demo.run_smoke_check(Path(tmp))
            self.assertFalse(report["ok"])

            res = run_cli("offline_demo.py", "--root", tmp, "--check")
            self.assertEqual(res.returncode, 1)
            self.assertIn("FAIL", res.stdout)

    def test_missing_root_exits_2(self) -> None:
        res = run_cli("offline_demo.py", "--root", "/nonexistent/dir", "--check")
        self.assertEqual(res.returncode, 2)
        self.assertNotIn("Traceback", res.stderr)


if __name__ == "__main__":
    unittest.main()
