"""End-to-end and frontend unit tests for taskmarket-visualizer.

Covers:
1. Full local HTTP server serving index.html, app.js, styles.css, data/data.json,
   and static assets with HTTP 200 and valid payloads.
2. Complete app.js execution in Node.js against the real served data/data.json:
   initial render, chain switching, range/metric toggles, open-task search/filter/sort,
   CSV exports, stale banner thresholds, resize handling, fetch error banner, and
   helper unit assertions.
3. scripts/fetch.py __main__ entrypoint execution (bringing Python coverage to 100%).
"""

import http.server
import json
import os
import runpy
import shutil
import socketserver
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.request
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(ROOT, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def log_message(self, format, *args):
        pass


def _start_static_server():
    httpd = socketserver.TCPServer(("127.0.0.1", 0), _QuietHandler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port


class TestStaticServerE2E(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd, cls.port = _start_static_server()
        cls.base = f"http://127.0.0.1:{cls.port}"

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def test_all_core_assets_served_with_200(self):
        assets = [
            ("/", "text/html"),
            ("/index.html", "text/html"),
            ("/i18n.js", "javascript"),
            ("/app.js", "javascript"),
            ("/styles.css", "text/css"),
            ("/data/data.json", "application/json"),
            ("/mark.png", "image/png"),
            ("/og.png", "image/png"),
            ("/robots.txt", "text/plain"),
            ("/sitemap.xml", "xml"),
        ]
        for path, expected_ct in assets:
            with urllib.request.urlopen(self.base + path, timeout=5) as resp:
                self.assertEqual(resp.status, 200, path)
                ct = resp.headers.get("Content-Type", "")
                self.assertIn(expected_ct, ct, f"{path}: {ct}")
                body = resp.read()
                self.assertGreater(len(body), 0, path)

    def test_served_data_json_has_all_fields_required_by_app_js(self):
        with urllib.request.urlopen(self.base + "/data/data.json", timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        self.assertIn("fetchedAt", data)
        self.assertIn("endpoints", data)
        self.assertIn("notes", data)
        for cid in ("4217", "8453"):
            ch = data["chains"][cid]
            self.assertIn("marketStats", ch)
            self.assertIn("timeSeries", ch)
            for rng in ("7d", "30d", "90d", "all"):
                self.assertIn(rng, ch["timeSeries"])
            self.assertIn("heatmapHourOfWeek", ch)
            self.assertIn("activityFeed", ch)
        comb = data["combined"]
        for key in (
            "putUp30d",
            "paid30d",
            "payoutRatio30d",
            "created30d",
            "completed30d",
            "settlements30d",
            "mode",
            "status",
            "postersPerWeek",
            "topPosters",
            "newestOpen",
        ):
            self.assertIn(key, comb, key)


_NODE_HARNESS = r"""
const fs = require("fs");
const vm = require("vm");
const assert = require("assert");

const appPath = process.argv[1];
const dataUrl = process.argv[2];
const path = require("path");
const i18nSource = fs.readFileSync(path.join(path.dirname(appPath), "i18n.js"), "utf8");
const appSource = fs.readFileSync(appPath, "utf8");

function makeElement(tag, id, attrs = {}) {
  const listeners = {};
  const classes = new Set((attrs.class || "").split(/\s+/).filter(Boolean));
  const attributes = { ...attrs };
  const el = {
    tagName: tag.toUpperCase(),
    id: id || "",
    dataset: { ...(attrs.dataset || {}) },
    innerHTML: "",
    textContent: "",
    value: "",
    hidden: false,
    href: "",
    download: "",
    style: {},
    clientWidth: 640,
    parentElement: { clientWidth: 640 },
    classList: {
      add: c => classes.add(c),
      remove: c => classes.delete(c),
      contains: c => classes.has(c),
    },
    setAttribute: (k, v) => { attributes[k] = String(v); },
    getAttribute: k => attributes[k] ?? null,
    addEventListener: (ev, fn) => { (listeners[ev] = listeners[ev] || []).push(fn); },
    dispatch: (ev, eventObj = {}) => {
      for (const fn of listeners[ev] || []) fn({ target: el, ...eventObj });
    },
    click: () => {
      el._clicked = (el._clicked || 0) + 1;
      for (const fn of listeners.click || []) fn({ target: el });
    },
    remove: () => { el._removed = true; },
    getContext: () => ({
      setTransform() {},
      clearRect() {},
      beginPath() {},
      moveTo() {},
      lineTo() {},
      closePath() {},
      stroke() {},
      fill() {},
      fillText() {},
      arc() {},
    }),
  };
  return el;
}

function buildHarness(fetchImpl) {
  const byId = {};
  const ids = [
    "asof", "stale-banner", "chain-note", "cmp-tempo", "cmp-base",
    "headlines", "flow-bars", "funnel", "chart", "chart-total",
    "series-note", "by-mode", "by-status", "outcome-note",
    "poster-chart", "poster-insights", "heat", "heat-note",
    "feed-list", "open-search", "open-mode", "open-sort",
    "export-open", "export-summary", "open-count", "insights",
    "endpoints", "methods-notes",
  ];
  for (const id of ids) byId[id] = makeElement("div", id);
  byId["chart"].setAttribute("height", "260");
  byId["poster-chart"].setAttribute("height", "180");
  const openTbody = makeElement("tbody", "open-tasks-tbody");

  const chainBtns = [
    makeElement("button", "", {
      class: "on",
      dataset: { chain: "4217" },
      "aria-pressed": "true",
    }),
    makeElement("button", "", {
      dataset: { chain: "8453" },
      "aria-pressed": "false",
    }),
  ];
  const rangeBtns = ["7d", "30d", "90d", "all"].map(r =>
    makeElement("button", "", {
      class: r === "30d" ? "on" : "",
      dataset: { range: r },
      "aria-pressed": r === "30d" ? "true" : "false",
    })
  );
  const metrics = ["activeAgents", "tasksCreated", "rewardVolume", "paidVolume"];
  const metricBtns = metrics.map(m =>
    makeElement("button", "", {
      class: m === "activeAgents" ? "on" : "",
      dataset: { metric: m },
      "aria-pressed": m === "activeAgents" ? "true" : "false",
    })
  );

  const downloads = [];
  const alerts = [];
  const winListeners = {};
  let rafCallback = null;

  const document = {
    querySelector: sel => {
      if (sel === "#open-tasks tbody") return openTbody;
      if (sel.startsWith("#")) return byId[sel.slice(1)] || null;
      return null;
    },
    querySelectorAll: sel => {
      if (sel === ".chain-toggle button") return chainBtns;
      if (sel === "#range-seg button") return rangeBtns;
      if (sel === "#metric-seg button") return metricBtns;
      return [];
    },
    createElement: tag => makeElement(tag, ""),
    body: {
      appendChild: el => { downloads.push(el); },
      insertAdjacentHTML: (_pos, html) => { alerts.push(html); },
    },
  };

  const blobs = [];
  class FakeBlob {
    constructor(parts, opts) {
      this.text = parts.join("");
      this.type = opts && opts.type;
    }
  }

  const sandbox = {
    console,
    Date,
    Math,
    Number,
    String,
    Array,
    Object,
    Set,
    JSON,
    Promise,
    setTimeout: fn => { fn(); return 1; },
    requestAnimationFrame: fn => { rafCallback = fn; return 1; },
    Blob: FakeBlob,
    URL: {
      createObjectURL: blob => {
        blobs.push(blob);
        return "blob:fake-" + blobs.length;
      },
      revokeObjectURL: () => {},
    },
    fetch: fetchImpl,
    document,
    window: {
      devicePixelRatio: 2,
      addEventListener: (ev, fn) => {
        (winListeners[ev] = winListeners[ev] || []).push(fn);
      },
    },
  };

  const ctx = vm.createContext(sandbox);
  vm.runInContext(i18nSource, ctx, { filename: "i18n.js" });
  sandbox.I18N = sandbox.window.I18N;
  vm.runInContext(appSource, ctx, { filename: "app.js" });
  const helpers = vm.runInContext(
    "({ fmt, money, shortAddr, moneyField, esc, csvCell, rel })",
    ctx
  );

  return {
    ctx,
    helpers,
    byId,
    openTbody,
    chainBtns,
    rangeBtns,
    metricBtns,
    downloads,
    blobs,
    alerts,
    winListeners,
    runRaf: () => {
      if (rafCallback) {
        const cb = rafCallback;
        rafCallback = null;
        cb();
      }
    },
  };
}

async function main() {
  // 1. Live E2E against served data/data.json
  const realResp = await fetch(dataUrl);
  assert.strictEqual(realResp.status, 200);
  const realJson = await realResp.json();

  const h = buildHarness(async () => ({
    json: async () => JSON.parse(JSON.stringify(realJson)),
  }));
  await new Promise(r => setImmediate(r));
  await new Promise(r => setImmediate(r));

  // Verify initial render populated all sections
  assert.ok(h.byId["asof"].textContent.includes("UTC"));
  assert.ok(h.byId["cmp-tempo"].innerHTML.includes("Registered workers"));
  assert.ok(h.byId["cmp-base"].innerHTML.includes("Open tasks"));
  assert.ok(h.byId["headlines"].innerHTML.includes("Active agents"));
  assert.ok(h.byId["flow-bars"].innerHTML.includes("Rewards put up"));
  assert.ok(h.byId["funnel"].innerHTML.includes("settlements"));
  assert.ok(h.byId["chart-total"].textContent.includes("Total 30d"));
  assert.ok(h.byId["by-mode"].innerHTML.includes("bar-row"));
  assert.ok(h.byId["by-status"].innerHTML.includes("bar-row"));
  assert.ok(h.byId["outcome-note"].textContent.includes("Bounty dominates"));
  assert.ok(h.byId["poster-insights"].innerHTML.includes("Top poster"));
  assert.ok(h.byId["heat"].innerHTML.includes("cell"));
  assert.ok(h.byId["feed-list"].innerHTML.includes("<li>"));
  assert.ok(h.byId["open-count"].textContent.includes("Showing all"));
  assert.ok(h.byId["insights"].innerHTML.includes("Concentrated"));
  assert.ok(h.byId["endpoints"].innerHTML.includes("<li>"));

  // Chain toggle: idempotent click on 4217, switch to 8453, switch back to 4217
  h.chainBtns[0].click();
  assert.strictEqual(h.chainBtns[0].getAttribute("aria-pressed"), "true");
  h.chainBtns[1].click();
  assert.strictEqual(h.chainBtns[1].getAttribute("aria-pressed"), "true");
  assert.strictEqual(h.chainBtns[0].getAttribute("aria-pressed"), "false");
  assert.ok(h.byId["chain-note"].textContent.includes("Base (USDC)"));
  h.chainBtns[0].click();
  assert.ok(h.byId["chain-note"].textContent.includes("Tempo (OUSD)"));

  // Time range and metric toggles
  for (const btn of h.rangeBtns) {
    btn.click();
    assert.strictEqual(btn.getAttribute("aria-pressed"), "true");
    assert.ok(h.byId["chart-total"].textContent.includes("Total " + btn.dataset.range));
  }
  for (const btn of h.metricBtns) {
    btn.click();
    assert.strictEqual(btn.getAttribute("aria-pressed"), "true");
  }

  // Open tasks search, mode filter, sorting, and no-match state
  h.byId["open-sort"].value = "reward-desc";
  h.byId["open-sort"].dispatch("change");
  h.byId["open-sort"].value = "reward-asc";
  h.byId["open-sort"].dispatch("change");
  h.byId["open-sort"].value = "oldest";
  h.byId["open-sort"].dispatch("change");
  h.byId["open-sort"].value = "newest";
  h.byId["open-sort"].dispatch("change");

  h.byId["open-search"].value = "___definitely_no_task_matches_this_xyz___";
  h.byId["open-search"].dispatch("input");
  assert.ok(h.openTbody.innerHTML.includes("No open tasks match this search."));
  assert.ok(h.byId["open-count"].textContent.includes("Showing 0 of"));

  h.byId["open-search"].value = "";
  h.byId["open-search"].dispatch("input");

  // CSV exports (open tasks + summary)
  h.byId["export-open"].click();
  h.byId["export-summary"].click();
  assert.strictEqual(h.downloads.length, 2);
  assert.strictEqual(h.downloads[0].download, "taskmarket-open-tasks.csv");
  assert.strictEqual(h.downloads[1].download, "taskmarket-summary.csv");
  assert.ok(h.blobs[0].text.startsWith("referenceCode,title,mode,chainId,rewardUsd,createdAt,requester\n"));
  assert.ok(h.blobs[1].text.startsWith("metric,value\n"));

  // Window resize redraw via requestAnimationFrame
  for (const fn of h.winListeners.resize || []) fn();
  h.runRaf();

  // Pure helper unit tests inside vm context
  assert.strictEqual(h.helpers.fmt(null), "—");
  assert.strictEqual(h.helpers.fmt(12345), "12,345");
  assert.strictEqual(h.helpers.money(99.6), "$100");
  assert.strictEqual(h.helpers.shortAddr("0x1234567890abcdef"), "0x1234…cdef");
  assert.strictEqual(h.helpers.shortAddr(""), "—");
  assert.strictEqual(h.helpers.moneyField("2500000"), 2.5);
  assert.strictEqual(h.helpers.moneyField(500000), 0.5);
  assert.strictEqual(h.helpers.moneyField(null), 0);
  assert.strictEqual(
    h.helpers.esc(`<a href="x">&'`),
    "&lt;a href=&quot;x&quot;&gt;&amp;&#39;"
  );
  assert.strictEqual(h.helpers.csvCell("plain"), "plain");
  assert.strictEqual(h.helpers.csvCell('a, "b"\nc'), '"a, ""b""\nc"');
  assert.strictEqual(h.helpers.csvCell(null), "");
  const ago = ms => new Date(Date.now() - ms).toISOString();
  assert.strictEqual(h.helpers.rel(ago(10 * 1000)), "just now");
  assert.strictEqual(h.helpers.rel(ago(5 * 60 * 1000)), "5m ago");
  assert.strictEqual(h.helpers.rel(ago(3 * 3600 * 1000)), "3h ago");
  assert.strictEqual(h.helpers.rel(ago(4 * 86400 * 1000)), "4d ago");

  // 2. Stale banner thresholds: fresh (<2h), hours old (5h), days old (72h)
  const freshData = JSON.parse(JSON.stringify(realJson));
  freshData.fetchedAt = new Date(Date.now() - 10 * 60 * 1000).toISOString();
  const hFresh = buildHarness(async () => ({ json: async () => freshData }));
  await new Promise(r => setImmediate(r));
  await new Promise(r => setImmediate(r));
  assert.strictEqual(hFresh.byId["stale-banner"].hidden, true);

  const staleHoursData = JSON.parse(JSON.stringify(realJson));
  staleHoursData.fetchedAt = new Date(Date.now() - 5 * 3600 * 1000).toISOString();
  const hHours = buildHarness(async () => ({ json: async () => staleHoursData }));
  await new Promise(r => setImmediate(r));
  await new Promise(r => setImmediate(r));
  assert.strictEqual(hHours.byId["stale-banner"].hidden, false);
  assert.ok(hHours.byId["stale-banner"].textContent.includes("5 hours old"));

  const staleDaysData = JSON.parse(JSON.stringify(realJson));
  staleDaysData.fetchedAt = new Date(Date.now() - 72 * 3600 * 1000).toISOString();
  const hDays = buildHarness(async () => ({ json: async () => staleDaysData }));
  await new Promise(r => setImmediate(r));
  await new Promise(r => setImmediate(r));
  assert.strictEqual(hDays.byId["stale-banner"].hidden, false);
  assert.ok(hDays.byId["stale-banner"].textContent.includes("3 days old"));

  // 3. Fetch error renders role="alert" banner
  const hErr = buildHarness(async () => { throw new Error("network down"); });
  await new Promise(r => setImmediate(r));
  await new Promise(r => setImmediate(r));
  assert.strictEqual(hErr.alerts.length, 1);
  assert.ok(hErr.alerts[0].includes('role="alert"'));
  assert.ok(hErr.alerts[0].includes("network down"));

  console.log("APP_JS_E2E_OK");
}

main().catch(err => {
  console.error(err);
  process.exit(1);
});
"""


class TestAppJsE2E(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd, cls.port = _start_static_server()
        cls.data_url = f"http://127.0.0.1:{cls.port}/data/data.json"

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def test_app_js_full_interactive_and_unit_suite(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed in this environment")
        res = subprocess.run(
            [node, "-e", _NODE_HARNESS, os.path.join(ROOT, "app.js"), self.data_url],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(
            res.returncode,
            0,
            f"node harness failed:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}",
        )
        self.assertIn("APP_JS_E2E_OK", res.stdout)


class TestFetchMainEntrypoint(unittest.TestCase):
    def test_fetch_script_main_entrypoint(self):
        """Covers scripts/fetch.py `if __name__ == '__main__': main()`."""
        payloads = {
            "/api/market/stats": {"registeredWorkers": 10},
            "/api/stats/breakdowns": {"status": [], "mode": []},
            "/api/stats/platform-time-series": [],
            "/api/stats/activity-heatmap": {"cells": []},
            "/api/stats/activity-feed": {"items": []},
            "/api/tasks": {
                "tasks": [
                    {
                        "id": "t-1",
                        "title": "Sample task",
                        "status": "open",
                        "mode": "bounty",
                        "rewardAmount": "1000000",
                        "requester": "0xabc",
                        "createdAt": "2026-12-20T00:00:00Z",
                    }
                ],
                "hasMore": False,
            },
        }

        def fake_run(cmd, **_kwargs):
            url = cmd[-1]
            for prefix, body in payloads.items():
                if prefix in url:
                    return subprocess.CompletedProcess(
                        cmd, 0, stdout=json.dumps(body), stderr=""
                    )
            raise AssertionError(f"unexpected url: {url}")

        with tempfile.TemporaryDirectory() as tmp:
            out_path = os.path.join(tmp, "data", "data.json")
            orig_join = os.path.join

            suffix = orig_join("data", "data.json")

            def patched_join(*parts):
                res = orig_join(*parts)
                if isinstance(res, str) and res.endswith(suffix):
                    return out_path
                return res

            with (
                mock.patch("subprocess.run", side_effect=fake_run),
                mock.patch("time.sleep"),
                mock.patch("os.path.join", side_effect=patched_join),
                mock.patch.dict(sys.modules, {"make_og": mock.MagicMock()}),
            ):
                runpy.run_path(
                    os.path.join(SCRIPTS_DIR, "fetch.py"), run_name="__main__"
                )

            self.assertTrue(os.path.exists(out_path))
            with open(out_path) as f:
                written = json.load(f)
            self.assertEqual(written["combined"]["totalTasks"], 1)


if __name__ == "__main__":
    unittest.main()
