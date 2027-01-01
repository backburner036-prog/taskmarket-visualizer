"""Tests for scripts/fetch.py helpers and the committed data snapshot.

Run: python3 -m unittest discover -s tests -v
No network access is required.
"""

import json
import os
import sys
import unittest
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import fetch  # noqa: E402


class TestToUsd(unittest.TestCase):
    def test_smallest_units(self):
        self.assertEqual(fetch.to_usd(1_000_000), 1.0)
        self.assertEqual(fetch.to_usd(2_500_000), 2.5)
        self.assertEqual(fetch.to_usd(0), 0.0)

    def test_string_amount(self):
        self.assertEqual(fetch.to_usd("1500000"), 1.5)

    def test_garbage_is_zero(self):
        self.assertEqual(fetch.to_usd(None), 0)
        self.assertEqual(fetch.to_usd("not-a-number"), 0)
        self.assertEqual(fetch.to_usd({}), 0)


class TestWeekKey(unittest.TestCase):
    def test_iso_week(self):
        # 2026-12-28 is the Monday of ISO week 53 of 2026.
        self.assertEqual(fetch.week_key("2026-12-28T17:45:35Z"), "2026-W53")

    def test_year_boundary(self):
        # 2027-01-01 still belongs to ISO week 53 of 2026.
        self.assertEqual(fetch.week_key("2027-01-01T00:00:00Z"), "2026-W53")

    def test_zero_padding(self):
        self.assertEqual(fetch.week_key("2026-01-05T12:00:00Z"), "2026-W02")


class TestChains(unittest.TestCase):
    def test_both_chains_present(self):
        self.assertEqual(set(fetch.CHAINS), {"4217", "8453"})
        self.assertEqual(fetch.CHAINS["4217"]["currency"], "OUSD")
        self.assertEqual(fetch.CHAINS["8453"]["currency"], "USDC")


class TestPartialFetchGuards(unittest.TestCase):
    def test_rate_limit_payload_is_error(self):
        payload = {
            "message": "Public read capacity reached; retry shortly",
            "code": "TOO_MANY_REQUESTS",
            "data": {"code": "TOO_MANY_REQUESTS", "httpStatus": 429},
            "error": "Public read capacity reached; retry shortly",
        }
        self.assertTrue(fetch.is_error_payload(payload))

    def test_real_payloads_are_not_errors(self):
        self.assertFalse(fetch.is_error_payload({"tasks": [], "hasMore": False}))
        self.assertFalse(fetch.is_error_payload({"items": [], "nextCursor": None}))
        self.assertFalse(fetch.is_error_payload({"registeredWorkers": 1}))
        self.assertFalse(fetch.is_error_payload([{"bucket": "2026-12-28"}]))

    def test_error_key_alone_is_error_unless_data_present(self):
        self.assertTrue(fetch.is_error_payload({"error": "upstream timeout"}))
        self.assertFalse(fetch.is_error_payload({"error": "warn", "tasks": []}))
        self.assertFalse(fetch.is_error_payload({"error": "warn", "items": []}))
        self.assertFalse(fetch.is_error_payload(None))
        self.assertFalse(fetch.is_error_payload("error"))

    def test_abort_on_drastic_shrink(self):
        self.assertTrue(fetch.should_abort(500, 6872))
        self.assertTrue(fetch.should_abort(0, 6872))
        self.assertTrue(fetch.should_abort(49, 100))

    def test_no_abort_on_normal_growth_boundary_or_first_run(self):
        self.assertFalse(fetch.should_abort(6900, 6872))
        self.assertFalse(fetch.should_abort(4000, 6872))
        self.assertFalse(fetch.should_abort(50, 100))
        self.assertFalse(fetch.should_abort(500, 0))


class TestCommittedSnapshot(unittest.TestCase):
    """The committed data/data.json must keep the shape app.js renders."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROOT, "data", "data.json")) as fh:
            cls.data = json.load(fh)

    def test_fetched_at_parses(self):
        parsed = datetime.fromisoformat(self.data["fetchedAt"].replace("Z", "+00:00"))
        self.assertIsNotNone(parsed.tzinfo)

    def test_chains_shape(self):
        for cid in ("4217", "8453"):
            chain = self.data["chains"][cid]
            for key in (
                "marketStats",
                "breakdowns",
                "timeSeries",
                "heatmapHourOfWeek",
                "activityFeed",
            ):
                self.assertIn(key, chain, f"chain {cid} missing {key}")
            for key in ("registeredWorkers", "activeAgents7d", "openTasks"):
                self.assertIn(key, chain["marketStats"])

    def test_combined_shape(self):
        combined = self.data["combined"]
        for key in (
            "totalTasks",
            "distinctPosters",
            "postersPerWeek",
            "topPosters",
            "putUp30d",
            "paid30d",
            "newestOpen",
        ):
            self.assertIn(key, combined)

    def test_open_tasks_shape(self):
        # Dashboard search/filter/sort + CSV export read these fields.
        rows = self.data["combined"]["newestOpen"]
        self.assertGreater(len(rows), 12)
        self.assertLessEqual(len(rows), 100)
        for row in rows:
            for key in (
                "referenceCode",
                "title",
                "mode",
                "chainId",
                "rewardUsd",
                "createdAt",
                "requester",
            ):
                self.assertIn(key, row)
            self.assertIn(row["chainId"], (4217, 8453))
            self.assertGreaterEqual(row["rewardUsd"], 0)

    def test_numbers_are_not_negative(self):
        combined = self.data["combined"]
        self.assertGreaterEqual(combined["totalTasks"], 0)
        self.assertGreaterEqual(combined["putUp30d"], 0)
        self.assertGreaterEqual(combined["paid30d"], 0)
        self.assertTrue(0 <= combined["payoutRatio30d"] <= 1)


class TestRepoGuards(unittest.TestCase):
    """Keep the open-source basics this repo is published under."""

    def test_readme_credits_sponsor(self):
        with open(os.path.join(ROOT, "README.md")) as fh:
            readme = fh.read()
        self.assertIn("Sponsored by [Sandcovery](https://www.sandcovery.com).", readme)

    def test_mit_license_present(self):
        with open(os.path.join(ROOT, "LICENSE")) as fh:
            self.assertIn("MIT License", fh.read())


if __name__ == "__main__":
    unittest.main()
