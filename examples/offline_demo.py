#!/usr/bin/env python3
"""Serve the Taskmarket dashboard locally or run an automated offline smoke check.

Read-only, offline, Python stdlib only. Built by AKAS (Aksara Labs).

Usage:
    python3 examples/offline_demo.py                # serve on http://127.0.0.1:8000
    python3 examples/offline_demo.py --port 8080    # serve on custom port
    python3 examples/offline_demo.py --check        # boot, verify endpoints, exit
"""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
REQUIRED_ASSETS = ("/", "/app.js", "/styles.css", "/data/data.json")


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    """Static handler that suppresses noisy per-request stderr logs in --check mode."""

    quiet = False

    def log_message(self, format: str, *args: Any) -> None:
        if not self.quiet:
            super().log_message(format, *args)


def make_server(
    root: Path, host: str, port: int, *, quiet: bool = False
) -> http.server.ThreadingHTTPServer:
    """Create a ThreadingHTTPServer rooted at the repository directory."""

    class BoundHandler(QuietHandler):
        pass

    BoundHandler.quiet = quiet
    handler = functools.partial(BoundHandler, directory=str(root))
    return http.server.ThreadingHTTPServer((host, port), handler)


def run_smoke_check(
    root: Path, host: str = "127.0.0.1", port: int = 0
) -> dict[str, Any]:
    """Start a temporary server, fetch core assets + data.json, and verify responses."""
    server = make_server(root, host, port, quiet=True)
    actual_port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    results: dict[str, Any] = {
        "url": f"http://{host}:{actual_port}",
        "checks": [],
        "ok": True,
    }
    try:
        for path in REQUIRED_ASSETS:
            url = f"http://{host}:{actual_port}{path}"
            try:
                with urllib.request.urlopen(url, timeout=10) as resp:
                    body = resp.read()
                    status = resp.status
            except (urllib.error.URLError, OSError) as exc:
                results["checks"].append(
                    {
                        "path": path,
                        "status": 0,
                        "bytes": 0,
                        "ok": False,
                        "error": str(exc),
                    }
                )
                results["ok"] = False
                continue

            entry: dict[str, Any] = {
                "path": path,
                "status": status,
                "bytes": len(body),
                "ok": status == 200 and len(body) > 0,
            }
            if path == "/" and b"<title>" not in body:
                entry["ok"] = False
                entry["error"] = "missing <title> tag in index.html"
            elif path == "/data/data.json":
                try:
                    payload = json.loads(body.decode("utf-8"))
                    entry["fetchedAt"] = payload.get("fetchedAt")
                    entry["totalTasks"] = (payload.get("combined") or {}).get(
                        "totalTasks"
                    )
                    if not entry["fetchedAt"] or not isinstance(
                        entry["totalTasks"], int
                    ):
                        entry["ok"] = False
                        entry["error"] = "snapshot missing fetchedAt or totalTasks"
                except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                    entry["ok"] = False
                    entry["error"] = f"invalid JSON: {exc}"

            if not entry["ok"]:
                results["ok"] = False
            results["checks"].append(entry)
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    return results


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Serve the Taskmarket dashboard locally or run an offline smoke check."
        )
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=REPO_ROOT,
        help="Directory to serve (default: repository root).",
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Bind address (default: 127.0.0.1).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="Port to bind (default: 8000 for serve, 0/ephemeral for --check).",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Boot server, verify HTML/JS/CSS/data.json over HTTP, and exit.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit JSON output (used with --check).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if not args.root.is_dir():
        print(f"error: root directory does not exist: {args.root}", file=sys.stderr)
        return 2

    if args.check:
        port = 0 if args.port is None else args.port
        report = run_smoke_check(args.root, host=args.host, port=port)
        if args.as_json:
            print(json.dumps(report, indent=2))
        else:
            status_word = "PASS" if report["ok"] else "FAIL"
            print(f"Offline Dashboard Smoke Check: {status_word}")
            for chk in report["checks"]:
                mark = "OK" if chk["ok"] else "FAIL"
                extra = ""
                if "totalTasks" in chk:
                    extra = (
                        f" (fetchedAt={chk.get('fetchedAt')}, "
                        f"totalTasks={chk.get('totalTasks')})"
                    )
                if chk.get("error"):
                    extra += f" [{chk['error']}]"
                print(
                    f"  [{mark:4s}] {chk['path']:16s} "
                    f"HTTP {chk['status']} ({chk['bytes']:,} bytes){extra}"
                )
        return 0 if report["ok"] else 1

    port = 8000 if args.port is None else args.port
    server = make_server(args.root, args.host, port)
    actual_port = server.server_address[1]
    print(f"Serving Taskmarket dashboard from {args.root}")
    print(f"Open http://{args.host}:{actual_port}/  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
