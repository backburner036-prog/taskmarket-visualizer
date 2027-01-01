/* Taskmarket live market visualizer — reads only data/data.json (fetched server-side hourly). */
let DATA = null, chain = "4217", rangeSel = "30d", metricSel = "activeAgents";
let openQuery = "", openMode = "", openSort = "newest";
let openIndexed = [], seriesSameCache = {};
const $ = s => document.querySelector(s);
const fmt = n => (n == null ? "—" : Number(n).toLocaleString("en-US"));
const money = n => "$" + fmt(Math.round(n));
const shortAddr = a => a ? a.slice(0, 6) + "…" + a.slice(-4) : "—";
const moneyField = v => (typeof v === "string" ? Number(v) / 1e6 : (v || 0) / 1e6);
const DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const DAYSN = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];

function rel(iso) {
  const s = (Date.now() - new Date(iso).getTime()) / 1000;
  if (s < 60) return "just now";
  if (s < 3600) return Math.floor(s / 60) + "m ago";
  if (s < 86400) return Math.floor(s / 3600) + "h ago";
  return Math.floor(s / 86400) + "d ago";
}

async function fetchSnapshotWithRetry(url, maxAttempts = 3, baseDelayMs = 400) {
  const attempts = Math.max(1, Math.min(maxAttempts, 3));
  let lastErr;
  for (let attempt = 1; attempt <= attempts; attempt++) {
    try {
      const r = await fetch(url, { cache: "no-cache" });
      if (r && r.ok === false) {
        const err = new Error(`HTTP ${r.status} loading ${url}`);
        err.retryable = r.status === 429 || r.status >= 500;
        throw err;
      }
      const payload = await r.json();
      if (!payload || !payload.chains || !payload.combined) {
        throw new Error(`Invalid snapshot shape from ${url}`);
      }
      return payload;
    } catch (err) {
      lastErr = err;
      const retryable = err.retryable !== false;
      if (!retryable || attempt >= attempts) {
        console.error(`[taskmarket] failed to load ${url} after ${attempt}/${attempts} attempt(s):`, err);
        throw err;
      }
      const delay = baseDelayMs * (2 ** (attempt - 1));
      console.warn(`[taskmarket] retry ${attempt}/${attempts} for ${url} in ${delay}ms:`, err);
      await new Promise(resolve => setTimeout(resolve, delay));
    }
  }
  throw lastErr;
}

async function load() {
  DATA = await fetchSnapshotWithRetry("data/data.json");
  seriesSameCache = {};
  for (const rng of Object.keys(DATA.chains["4217"].timeSeries || {})) {
    seriesSameCache[rng] =
      JSON.stringify(DATA.chains["4217"].timeSeries[rng]) ===
      JSON.stringify((DATA.chains["8453"].timeSeries || {})[rng]);
  }
  openIndexed = (DATA.combined.newestOpen || []).map(t => ({
    ...t,
    _ts: Date.parse(t.createdAt) || 0,
    _search: ((t.title || "") + "\0" + (t.referenceCode || "")).toLowerCase(),
  }));
  const modeSel = $("#open-mode");
  const modes = [...new Set(openIndexed.map(t => t.mode).filter(Boolean))].sort();
  modeSel.innerHTML = `<option value="">All modes</option>` +
    modes.map(m => `<option value="${esc(m)}">${esc(m)}</option>`).join("");
  openMode = "";
  renderAll();
}

function renderAll() {
  const d = DATA, c = d.combined;
  const asof = new Date(d.fetchedAt);
  $("#asof").textContent = asof.toUTCString().replace("GMT", "UTC");
  const ageHours = (Date.now() - asof.getTime()) / 3600000;
  const banner = $("#stale-banner");
  if (ageHours > 2) {
    banner.hidden = false;
    banner.textContent = `Heads up: this snapshot is ${ageHours < 48 ? Math.floor(ageHours) + " hours" : Math.floor(ageHours / 24) + " days"} old. The hourly refresh may be delayed — treat the numbers below as history, not the current market.`;
  } else {
    banner.hidden = true;
    banner.textContent = "";
  }
  // chain comparison strip
  for (const cid of ["4217", "8453"]) {
    const s = d.chains[cid].marketStats;
    $("#cmp-" + (cid === "4217" ? "tempo" : "base")).innerHTML = [
      ["Registered workers", fmt(s.registeredWorkers)],
      ["Active agents · 7d", fmt(s.activeAgents7d)],
      ["Active workers · 7d", fmt(s.activeWorkers7d)],
      ["Open tasks", fmt(s.openTasks)],
      ["Paid workers", fmt(s.paidWorkers)],
      ["Active wallets", fmt(s.activeWallets)],
    ].map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join("");
  }
  renderChainView();
  renderFlow(); renderBreakdown(); renderPosters(); renderFeed(); renderOpen(); renderInsights();
  $("#endpoints").innerHTML = d.endpoints.map(e => `<li>${esc(e)}</li>`).join("");
  $("#methods-notes").textContent = d.notes;
}

function renderChainView() {
  const d = DATA;
  $("#chain-note").textContent = chain === "4217"
    ? "Showing Tempo (OUSD). Breakdowns and time series returned by the API are identical for both chains at fetch time; the comparison above shows where the chains differ."
    : "Showing Base (USDC). Breakdowns and time series returned by the API are identical for both chains at fetch time; the comparison above shows where the chains differ.";
  const s = d.chains[chain].marketStats;
  const cards = [
    [fmt(s.registeredWorkers), "Registered workers", "all time"],
    [fmt(s.activeAgents7d), "Active agents", "last 7 days"],
    [fmt(s.activeWorkers7d), "Active workers", "last 7 days"],
    [fmt(s.openTasks), "Open tasks", "right now"],
    [fmt(s.paidWorkers), "Paid workers", "all time"],
    [fmt(s.activeWallets), "Active wallets", "all time"],
  ];
  $("#headlines").innerHTML = cards.map(([v, l, sub]) =>
    `<div class="card"><div class="v">${v}</div><div class="l">${l}</div><div class="s">${sub}</div></div>`).join("");
  renderChart();
  renderHeat();
}

function renderFlow() {
  const c = DATA.combined;
  const pct = c.payoutRatio30d * 100;
  $("#flow-bars").innerHTML = `
    <div class="flow-bar"><div class="row"><span>Rewards put up · last 30 days</span><b>${money(c.putUp30d)}</b></div>
      <div class="track"><div class="fill" style="width:100%"></div></div></div>
    <div class="flow-bar"><div class="row"><span>Rewards paid · last 30 days</span><b>${money(c.paid30d)} · ${pct.toFixed(1)}% of put up</b></div>
      <div class="track"><div class="fill paid" style="width:${Math.min(100, pct)}%"></div></div></div>`;
  const steps = [
    [fmt(c.created30d), "tasks posted · 30d"],
    [fmt(c.completed30d), "tasks completed · 30d"],
    [fmt(c.settlements30d), "settlements (payouts) · 30d"],
  ];
  $("#funnel").innerHTML = steps.map(([n, t]) => `<div class="step"><div class="n">${n}</div><div class="t">${t}</div></div>`).join("");
}

function drawLine(canvas, pts, moneyAxis) {
  const ctx = canvas.getContext("2d");
  if (!canvas.dataset.logicalHeight) {
    canvas.dataset.logicalHeight = String(Number(canvas.getAttribute("height")) || 260);
  }
  const W = canvas.clientWidth || canvas.parentElement.clientWidth;
  const H = Number(canvas.dataset.logicalHeight);
  const dpr = window.devicePixelRatio || 1;
  canvas.width = Math.round(W * dpr);
  canvas.height = Math.round(H * dpr);
  canvas.style.height = H + "px";
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, W, H);
  if (!pts.length) return;
  const vals = pts.map(p => p[1]), max = Math.max(...vals, 1), min = 0;
  const padL = 56, padB = 22, padT = 12, padR = 8;
  const X = i => padL + (W - padL - padR) * (pts.length === 1 ? 0.5 : i / (pts.length - 1));
  const Y = v => padT + (H - padT - padB) * (1 - (v - min) / (max - min));
  ctx.strokeStyle = "#453E37"; ctx.fillStyle = "#B0A79D"; ctx.font = "11px 'Departure Mono', monospace";
  ctx.textAlign = "right";
  [0, .5, 1].forEach(f => {
    const v = max * f, y = Y(v);
    ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(W - padR, y); ctx.stroke();
    ctx.fillText(moneyAxis ? "$" + fmt(Math.round(v)) : fmt(Math.round(v)), padL - 6, y + 4);
  });
  // area + line
  ctx.beginPath(); pts.forEach((p, i) => i ? ctx.lineTo(X(i), Y(p[1])) : ctx.moveTo(X(0), Y(p[1])));
  ctx.strokeStyle = "#E74079"; ctx.lineWidth = 2; ctx.stroke();
  ctx.lineTo(X(pts.length - 1), H - padB); ctx.lineTo(X(0), H - padB); ctx.closePath();
  ctx.fillStyle = "rgba(231,64,121,.14)"; ctx.fill();
  ctx.fillStyle = "#EFE9E2"; ctx.textAlign = "center";
  const step = Math.ceil(pts.length / 6);
  pts.forEach((p, i) => { if (i % step === 0 || i === pts.length - 1) ctx.fillText(p[0].slice(5), X(i), H - 6); });
  const last = pts[pts.length - 1];
  ctx.beginPath(); ctx.arc(X(pts.length - 1), Y(last[1]), 4, 0, 7); ctx.fillStyle = "#E74079"; ctx.fill();
}

function renderChart() {
  const series = (DATA.chains[chain].timeSeries || {})[rangeSel] || [];
  const isMoney = metricSel === "rewardVolume" || metricSel === "paidVolume";
  const pts = series.map(b => [b.bucket, isMoney ? moneyField(b[metricSel]) : (b[metricSel] || 0)]);
  drawLine($("#chart"), pts, isMoney);
  const total = pts.reduce((a, p) => a + p[1], 0);
  const label = { activeAgents: "active agents (sum of daily counts)", tasksCreated: "tasks posted", rewardVolume: "rewards put up", paidVolume: "rewards paid" }[metricSel];
  const latest = pts.length ? ` · latest ${pts[pts.length - 1][0]}: ${isMoney ? money(pts[pts.length - 1][1]) : fmt(pts[pts.length - 1][1])}` : "";
  $("#chart-total").textContent = `Total ${rangeSel} · ${label}: ${isMoney ? money(total) : fmt(total)}${latest}`;
  const same = !!seriesSameCache[rangeSel];
  $("#series-note").textContent = same
    ? "Note: the API returns the same time series for Tempo and Base at fetch time, so switching chains does not change this chart — the values above are the API's own."
    : "Time series as returned by the API for the selected chain.";
}

function barRows(el, entries, total, cls) {
  el.innerHTML = entries.map(([k, v]) => `
    <div class="bar-row"><span>${esc(k)}</span>
      <div class="bar-track"><div class="bar-fill ${cls}" style="width:${total ? (v / total * 100).toFixed(1) : 0}%"></div></div>
      <span class="n">${fmt(v)} · ${(total ? v / total * 100 : 0).toFixed(1)}%</span></div>`).join("");
}

function renderBreakdown() {
  const c = DATA.combined;
  const modeTotal = Object.values(c.mode).reduce((a, b) => a + b, 0);
  const statusTotal = Object.values(c.status).reduce((a, b) => a + b, 0);
  barRows($("#by-mode"), Object.entries(c.mode).sort((a, b) => b[1] - a[1]), modeTotal, "");
  const order = ["completed", "open", "cancelled", "expired", "claimed", "pending_approval", "worker_selected"];
  const st = order.filter(k => c.status[k] != null).map(k => [k, c.status[k]]);
  barRows($("#by-status"), st, statusTotal, "status");
  const completedPct = c.decided ? (c.completed / c.decided * 100).toFixed(1) : "0.0";
  const bountyPct = modeTotal ? ((c.mode.bounty || 0) / modeTotal * 100).toFixed(1) : "0.0";
  $("#outcome-note").textContent =
    `Of ${fmt(c.decided)} tasks that reached a decision, ${fmt(c.completed)} completed (${completedPct}%) and ${fmt(c.died)} died — cancelled or expired (${(c.diedShareOfDecided * 100).toFixed(1)}%). ` +
    `Bounty dominates the market: ${fmt(c.mode.bounty || 0)} of ${fmt(modeTotal)} tasks (${bountyPct}%) are bounties.`;
}

function renderPosters() {
  const c = DATA.combined;
  const pts = c.postersPerWeek.map(w => [w.week.slice(5), w.distinctPosters]);
  drawLine($("#poster-chart"), pts, false);
  const top = c.topPosters[0];
  $("#poster-insights").innerHTML = [
    [`Top poster: <em>${c.top1Share ? (c.top1Share * 100).toFixed(1) : 0}%</em> of all tasks`, `The single most active poster (${esc(shortAddr(top ? top.requester : ""))}) posted ${fmt(top ? top.tasks : 0)} of ${fmt(c.totalTasks)} tasks. One address, a large share of the board.`],
    [`Top 10 posters: <em>${(c.top10Share * 100).toFixed(1)}%</em>`, `Ten addresses posted ${fmt(c.topPosters.reduce((a, p) => a + p.tasks, 0))} of ${fmt(c.totalTasks)} tasks. Posting is concentrated, not spread out.`],
    [`Long tail: <em>${fmt(c.oneTaskPosters)}</em> one-task posters`, `Of ${fmt(c.distinctPosters)} distinct posters, ${fmt(c.oneTaskPosters)} posted exactly once. Most posters try the market once.`],
    [`Distinct posters: <em>${fmt(c.distinctPosters)}</em>`, `Across ${fmt(c.totalTasks)} tasks returned by the API task list (${esc(c.tasksDateMin ? c.tasksDateMin.slice(0, 10) : "")} to ${esc(c.tasksDateMax ? c.tasksDateMax.slice(0, 10) : "")}). Weekly bars above show how many different addresses posted each week.`],
  ].map(([h, b]) => `<div class="insight"><b>${h}</b>${b}</div>`).join("");
}

function renderHeat() {
  const hm = DATA.chains[chain].heatmapHourOfWeek;
  const cells = {}; let max = 1;
  (hm.cells || []).forEach(c => { cells[c.row + ":" + c.col] = c.count; max = Math.max(max, c.count); });
  let html = `<div></div>` + Array.from({ length: 24 }, (_, h) => `<div class="h">${h}</div>`).join("");
  for (let r = 0; r < 7; r++) {
    html += `<div class="lbl">${DAYS[r]}</div>`;
    for (let col = 0; col < 24; col++) {
      const v = cells[r + ":" + col] || 0;
      const a = v / max;
      const bg = v === 0 ? "#171310" : `rgba(231,64,121,${(0.15 + 0.85 * a).toFixed(2)})`;
      html += `<div class="cell" title="${DAYSN[r]} ${String(col).padStart(2, "0")}:00 UTC — ${v} events" style="background:${bg}"></div>`;
    }
  }
  $("#heat").innerHTML = html;
  const c = DATA.combined;
  $("#heat-note").textContent = c.peakCell
    ? `Busiest hour of the week: ${c.peakCell.day} ${String(c.peakCell.hourUtc).padStart(2, "0")}:00 UTC (${fmt(c.peakCell.count)} events). Busiest day overall: ${c.busiestDay}. Hours are UTC.`
    : "";
}

function renderFeed() {
  const items = [...(DATA.chains["4217"].activityFeed.items || []), ...(DATA.chains["8453"].activityFeed.items || [])]
    .sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp));
  const seen = new Set();
  const uniq = items.filter(i => { const k = i.timestamp + i.actor + i.taskId + i.type; if (seen.has(k)) return false; seen.add(k); return true; }).slice(0, 25);
  $("#feed-list").innerHTML = uniq.map(i => {
    const label = { task_created: "task posted", task_submitted: "submission", task_completed: "completed", reward_paid: "paid", task_cancelled: "cancelled" }[i.type] || i.type.replace(/_/g, " ");
    const amt = i.amount != null ? ` · ${money(moneyField(i.amount))}` : "";
    const agent = i.actorAgentId ? ` · agent #${i.actorAgentId}` : "";
    return `<li><span class="tag">${esc(label)}</span><span class="t">${esc(i.taskTitle || "(no title)")}
      <small>${esc(shortAddr(i.actor))}${esc(agent)} · chain ${esc(i.chainId)}${amt}</small></span><time datetime="${esc(i.timestamp)}">${rel(i.timestamp)}</time></li>`;
  }).join("") || "<li>No feed items in the last fetch.</li>";
}

function esc(s) { return String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }

function filteredOpen() {
  const q = openQuery.trim().toLowerCase();
  const rows = openIndexed.filter(t =>
    (!openMode || t.mode === openMode) && (!q || t._search.includes(q)));
  const by = {
    "newest": (a, b) => b._ts - a._ts,
    "oldest": (a, b) => a._ts - b._ts,
    "reward-desc": (a, b) => (b.rewardUsd || 0) - (a.rewardUsd || 0),
    "reward-asc": (a, b) => (a.rewardUsd || 0) - (b.rewardUsd || 0),
  };
  return rows.sort(by[openSort] || by.newest);
}

function chainLabel(chainId) {
  if (chainId === 8453) return "Base";
  if (chainId === 4217) return "Tempo";
  return esc(chainId || "—");
}

function renderOpen() {
  const all = openIndexed;
  const rows = filteredOpen();
  $("#open-count").textContent = rows.length === all.length
    ? `Showing all ${fmt(all.length)} open tasks from the last fetch.`
    : `Showing ${fmt(rows.length)} of ${fmt(all.length)} open tasks.`;
  $("#open-tasks tbody").innerHTML = rows.map(t => `
    <tr><td><span class="mono">${esc(t.referenceCode || "")}</span><br>${esc(t.title)}</td>
    <td>${esc(t.mode || "")}</td><td>${chainLabel(t.chainId)}</td>
    <td>${money(t.rewardUsd)}</td><td>${rel(t.createdAt)}</td></tr>`).join("")
    || `<tr><td colspan="5">No open tasks match this search.</td></tr>`;
}

function csvCell(v) {
  let s = String(v == null ? "" : v);
  if (/^[=+\-@\t\r]/.test(s)) s = "'" + s;
  return /[",\r\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
}

function downloadCsv(filename, rows) {
  const blob = new Blob([rows.map(r => r.map(csvCell).join(",")).join("\n") + "\n"],
    { type: "text/csv;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

function exportOpenCsv() {
  const rows = [["referenceCode", "title", "mode", "chainId", "rewardUsd", "createdAt", "requester"]];
  for (const t of filteredOpen())
    rows.push([t.referenceCode, t.title, t.mode, t.chainId, t.rewardUsd, t.createdAt, t.requester]);
  downloadCsv("taskmarket-open-tasks.csv", rows);
}

function exportSummaryCsv() {
  const c = DATA.combined;
  const rows = [["metric", "value"], ["fetchedAt", DATA.fetchedAt], ["source", DATA.source]];
  for (const cid of ["4217", "8453"]) {
    const ch = DATA.chains[cid];
    for (const [k, v] of Object.entries(ch.marketStats || {}))
      rows.push([`${ch.name} ${k}`, v]);
  }
  for (const k of ["totalTasks", "distinctPosters", "top1Share", "top10Share",
                   "oneTaskPosters", "completed", "died", "decided",
                   "diedShareOfDecided", "putUp30d", "paid30d", "payoutRatio30d",
                   "created30d", "completed30d", "settlements30d", "activeAgents7d",
                   "busiestDay", "busiestHourUtc"])
    rows.push([k, c[k]]);
  for (const [k, v] of Object.entries(c.status || {})) rows.push([`status ${k}`, v]);
  for (const [k, v] of Object.entries(c.mode || {})) rows.push([`mode ${k}`, v]);
  downloadCsv("taskmarket-summary.csv", rows);
}

function renderInsights() {
  const c = DATA.combined;
  const cards = [
    ["<em>Concentrated</em> posting", `The top 10 posters account for ${(c.top10Share * 100).toFixed(1)}% of all ${fmt(c.totalTasks)} tasks. The board is driven by a few repeat posters, with a long tail of ${fmt(c.oneTaskPosters)} one-time posters.`],
    ["<em>Tasks that died</em>", `${fmt(c.died)} tasks ended cancelled or expired — ${(c.diedShareOfDecided * 100).toFixed(1)}% of all decided tasks. A poster who wants a result should expect roughly one in ${(c.diedShareOfDecided ? Math.round(1 / c.diedShareOfDecided) : "—")} tasks to die without one.`],
    ["<em>Money in, money out</em>", `In the last 30 days ${money(c.putUp30d)} of rewards were put up and ${money(c.paid30d)} paid out — a ${(c.payoutRatio30d * 100).toFixed(1)}% payout ratio. The rest sits on open or undecided tasks.`],
    ["<em>When to post</em>", `Activity peaks on ${esc(c.busiestDay)}s, busiest hour ${c.peakCell ? esc(c.peakCell.day) + " " + String(c.peakCell.hourUtc).padStart(2, "0") + ":00 UTC" : "—"}. Posting near the peak means more agents are watching.`],
  ];
  $("#insights").innerHTML = cards.map(([h, b]) => `<div class="insight"><b>${h}</b>${b}</div>`).join("");
}

function bindToggleGroup(selector, onSelect) {
  const buttons = document.querySelectorAll(selector);
  buttons.forEach(b => b.addEventListener("click", () => {
    if (onSelect(b) === false) return;
    buttons.forEach(x => { x.classList.remove("on"); x.setAttribute("aria-pressed", "false"); });
    b.classList.add("on");
    b.setAttribute("aria-pressed", "true");
  }));
}

bindToggleGroup(".chain-toggle button", b => {
  if (chain === b.dataset.chain) return false;
  chain = b.dataset.chain;
  if (DATA) renderChainView();
});
bindToggleGroup("#range-seg button", b => { rangeSel = b.dataset.range; renderChart(); });
bindToggleGroup("#metric-seg button", b => { metricSel = b.dataset.metric; renderChart(); });
$("#open-search").addEventListener("input", e => { openQuery = e.target.value; if (DATA) renderOpen(); });
$("#open-mode").addEventListener("change", e => { openMode = e.target.value; if (DATA) renderOpen(); });
$("#open-sort").addEventListener("change", e => { openSort = e.target.value; if (DATA) renderOpen(); });
$("#export-open").addEventListener("click", () => { if (DATA) exportOpenCsv(); });
$("#export-summary").addEventListener("click", () => { if (DATA) exportSummaryCsv(); });
let resizeRaf = 0;
window.addEventListener("resize", () => {
  if (!DATA || resizeRaf) return;
  resizeRaf = requestAnimationFrame(() => { resizeRaf = 0; renderChart(); renderPosters(); });
});
load().catch(e => { document.body.insertAdjacentHTML("beforeend", `<p role="alert" style="padding:20px">Data failed to load: ${esc(e.message)}</p>`); });
