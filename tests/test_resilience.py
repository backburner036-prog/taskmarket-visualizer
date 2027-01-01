"""Tests for error handling, structured logging, bounded retries, and atomic writes."""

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

from tests.test_fetch_main import fake_api, task  # noqa: E402

# Stub Pillow before importing make_og when Pillow is not installed.
_pil = types.ModuleType("PIL")
for _name in ("Image", "ImageDraw", "ImageFont"):
    setattr(_pil, _name, types.ModuleType(f"PIL.{_name}"))
sys.modules.setdefault("PIL", _pil)
for _name in ("Image", "ImageDraw", "ImageFont"):
    sys.modules.setdefault(f"PIL.{_name}", getattr(_pil, _name))

import make_og  # noqa: E402


class TestFetchResilience(unittest.TestCase):
    def test_get_caps_retries_at_three_and_logs_curl_stderr(self):
        calls = {"n": 0}
        sleeps = []

        def fake_run(cmd, **kwargs):
            calls["n"] += 1
            self.assertIn("--connect-timeout", cmd)
            raise subprocess.CalledProcessError(
                28, cmd, output="", stderr="curl: (28) Connection timed out\n"
            )

        with (
            mock.patch.object(fetch.subprocess, "run", fake_run),
            self.assertLogs("taskmarket.fetch", level="WARNING") as cm,
        ):
            with self.assertRaises(subprocess.CalledProcessError):
                fetch.get(
                    "/api/tasks?chainId=4217",
                    max_attempts=10,
                    base_delay=2,
                    sleep_fn=sleeps.append,
                )

        self.assertEqual(calls["n"], 3)
        self.assertEqual(sleeps, [2, 4])
        joined = "\n".join(cm.output)
        self.assertIn("Connection timed out", joined)
        self.assertIn("fetch failed 3/3", joined)

    def test_main_rejects_repeated_pagination_cursor(self):
        tasks = {
            "4217": [
                {
                    "tasks": [task("a", "p1", "2026-12-30T00:00:00Z")],
                    "hasMore": True,
                    "nextCursor": "0",
                }
            ],
            "8453": [{"tasks": [], "hasMore": False, "nextCursor": None}],
        }
        with (
            tempfile.TemporaryDirectory() as tmp,
            mock.patch.object(fetch, "OUT", os.path.join(tmp, "data.json")),
            mock.patch.object(fetch, "get", fake_api(tasks)),
            self.assertLogs("taskmarket.fetch", level="ERROR") as cm,
        ):
            with self.assertRaisesRegex(RuntimeError, "repeated pagination cursor"):
                fetch.main()
        self.assertTrue(any("repeated pagination cursor" in m for m in cm.output))

    def test_main_rejects_excessive_pagination_pages(self):
        def endless_get(path):
            if path.startswith("/api/tasks"):
                n = int(path.split("cursor=", 1)[1]) if "cursor=" in path else 0
                return {
                    "tasks": [task(f"t-{n}", "p1", "2026-12-30T00:00:00Z")],
                    "hasMore": True,
                    "nextCursor": str(n + 1),
                }
            return fake_api({"4217": [], "8453": []})(path)

        with (
            tempfile.TemporaryDirectory() as tmp,
            mock.patch.object(fetch, "OUT", os.path.join(tmp, "data.json")),
            mock.patch.object(fetch, "MAX_PAGES", 3),
            mock.patch.object(fetch, "get", endless_get),
        ):
            with self.assertRaisesRegex(RuntimeError, "pagination exceeded 3 pages"):
                fetch.main()

    def test_main_handles_empty_tasks_and_malformed_records(self):
        tasks = {
            "4217": [
                {
                    "tasks": [
                        "not-a-dict",
                        {"requester": "p0"},
                        {
                            "id": "bad-date",
                            "requester": "p1",
                            "createdAt": "not-an-iso-date",
                            "status": "completed",
                            "mode": "bounty",
                            "chainId": 4217,
                        },
                    ],
                    "hasMore": False,
                    "nextCursor": None,
                }
            ],
            "8453": [{"tasks": [], "hasMore": False, "nextCursor": None}],
        }
        og = types.SimpleNamespace(build=mock.Mock())
        with (
            tempfile.TemporaryDirectory() as tmp,
            mock.patch.object(fetch, "OUT", os.path.join(tmp, "data.json")),
            mock.patch.object(fetch, "get", fake_api(tasks)),
            mock.patch.dict(sys.modules, {"make_og": og}),
            self.assertLogs("taskmarket.fetch", level="WARNING") as cm,
        ):
            fetch.main()
            with open(os.path.join(tmp, "data.json"), encoding="utf-8") as fh:
                data = json.load(fh)

        self.assertEqual(data["combined"]["totalTasks"], 1)
        joined = "\n".join(cm.output)
        self.assertIn("skipping malformed task item", joined)
        self.assertIn("invalid createdAt", joined)

    def test_main_handles_zero_tasks_without_min_crash(self):
        tasks = {
            "4217": [{"tasks": [], "hasMore": False, "nextCursor": None}],
            "8453": [{"tasks": [], "hasMore": False, "nextCursor": None}],
        }
        og = types.SimpleNamespace(build=mock.Mock())
        with (
            tempfile.TemporaryDirectory() as tmp,
            mock.patch.object(fetch, "OUT", os.path.join(tmp, "data.json")),
            mock.patch.object(fetch, "get", fake_api(tasks)),
            mock.patch.dict(sys.modules, {"make_og": og}),
        ):
            fetch.main()
            with open(os.path.join(tmp, "data.json"), encoding="utf-8") as fh:
                data = json.load(fh)
        self.assertEqual(data["combined"]["totalTasks"], 0)
        self.assertIn("no dated tasks", data["notes"])

    def test_atomic_write_cleans_temp_file_on_replace_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, "data.json")
            with open(target, "w", encoding="utf-8") as fh:
                json.dump({"keep": True}, fh)
            with mock.patch.object(os, "replace", side_effect=OSError("disk full")):
                with self.assertRaisesRegex(OSError, "disk full"):
                    fetch._write_json_atomic(target, {"new": True})
            self.assertEqual(os.listdir(tmp), ["data.json"])
            with open(target, encoding="utf-8") as fh:
                self.assertEqual(json.load(fh), {"keep": True})


class TestMakeOgResilience(unittest.TestCase):
    def test_ensure_fonts_retries_and_cleans_partial_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            attempts = {"n": 0}
            sleeps = []

            def flaky_retrieve(url, filename):
                attempts["n"] += 1
                with open(filename, "wb") as fh:
                    fh.write(b"partial")
                if attempts["n"] == 1:
                    raise OSError("network reset")
                return filename, None

            with (
                mock.patch.object(make_og, "font_dir", return_value=tmp),
                mock.patch("urllib.request.urlretrieve", side_effect=flaky_retrieve),
                self.assertLogs("taskmarket.make_og", level="WARNING") as cm,
            ):
                make_og.ensure_fonts(
                    max_attempts=3, base_delay=0.1, sleep_fn=sleeps.append
                )

            self.assertEqual(sleeps, [0.1])
            self.assertTrue(any("font download retry 1/3" in m for m in cm.output))
            self.assertFalse(any(name.endswith(".part") for name in os.listdir(tmp)))


if __name__ == "__main__":
    unittest.main()
