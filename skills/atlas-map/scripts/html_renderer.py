#!/usr/bin/env python3
# Copyright 2026 gurodino (https://github.com/gurodino/code-atlas)
# SPDX-License-Identifier: Apache-2.0
"""Standalone HTML5 Canvas Force-Directed Graph Renderer for Code Atlas."""

from __future__ import annotations

import json
from typing import Any


def render_html(report: dict[str, Any]) -> str:
    payload = json.dumps(report, separators=(",", ":")).replace("</", "<\\/")
    repo_name = report["repository"]
    return f"""<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Code Atlas — {repo_name}</title>
<style>
  :root[data-theme="dark"] {{
    --bg:#0b1020; --panel:rgba(17,24,43,0.92); --border:rgba(148,163,184,0.18);
    --text:#f1f5f9; --muted:#94a3b8; --accent:#38bdf8; --danger:#fb7185;
    --ok:#34d399; --chip:rgba(56,189,248,0.12); --edge:rgba(148,163,184,0.26);
  }}
  :root[data-theme="light"] {{
    --bg:#f8fafc; --panel:rgba(255,255,255,0.94); --border:rgba(15,23,42,0.12);
    --text:#0f172a; --muted:#475569; --accent:#0284c7; --danger:#e11d48;
    --ok:#059669; --chip:rgba(2,132,199,0.10); --edge:rgba(71,85,105,0.25);
  }}
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  body {{
    font-family:-apple-system,BlinkMacSystemFont,"Inter","Segoe UI",sans-serif;
    background:var(--bg); color:var(--text); height:100vh; overflow:hidden;
    display:flex; flex-direction:column;
  }}
  header {{
    display:flex; align-items:center; justify-content:space-between; gap:12px;
    padding:10px 16px; background:var(--panel); border-bottom:1px solid var(--border);
    backdrop-filter:blur(12px); z-index:10; flex-wrap:wrap;
  }}
  .brand {{ display:flex; align-items:center; gap:10px; font-weight:700; font-size:15px; }}
  .brand-dot {{
    width:12px; height:12px; border-radius:50%;
    background:linear-gradient(135deg,#38bdf8,#818cf8);
    box-shadow:0 0 10px rgba(56,189,248,0.6);
  }}
  .stats {{ display:flex; gap:14px; font-size:12px; color:var(--muted); flex-wrap:wrap; }}
  .stats strong {{ color:var(--text); font-weight:600; }}
  .controls {{ display:flex; align-items:center; gap:8px; flex-wrap:wrap; }}
  input[type="search"] {{
    background:var(--bg); border:1px solid var(--border); color:var(--text);
    padding:6px 10px; border-radius:8px; font-size:12px; width:185px; outline:none;
  }}
  input[type="search"]:focus {{ border-color:var(--accent); }}
  .btn {{
    background:var(--chip); color:var(--text); border:1px solid var(--border);
    padding:5px 10px; border-radius:999px; font-size:11.5px; cursor:pointer;
    transition:0.15s; text-decoration:none;
  }}
  .btn:hover, .btn.active {{
    background:var(--accent); color:#0b1020; border-color:var(--accent); font-weight:600;
  }}
  .pro-badge {{
    background:linear-gradient(135deg,rgba(99,102,241,0.22),rgba(56,189,248,0.22));
    border:1px solid rgba(129,140,248,0.45); font-weight:600;
  }}
  main {{ flex:1; position:relative; display:flex; min-height:0; }}
  canvas {{ flex:1; width:100%; height:100%; cursor:grab; display:block; }}
  canvas:active {{ cursor:grabbing; }}
  aside {{
    width:320px; background:var(--panel); border-left:1px solid var(--border);
    padding:14px; overflow-y:auto; font-size:12.5px; display:flex; flex-direction:column; gap:12px;
  }}
  .card {{ border:1px solid var(--border); border-radius:10px; padding:10px 12px; background:rgba(128,128,128,0.04); }}
  .card h3 {{ font-size:12px; text-transform:uppercase; letter-spacing:0.05em; color:var(--muted); margin-bottom:8px; }}
  .metric-grid {{ display:grid; grid-template-columns:1fr 1fr; gap:8px; }}
  .metric {{ padding:6px 8px; border-radius:8px; background:var(--chip); }}
  .metric span {{ display:block; font-size:10.5px; color:var(--muted); }}
  .metric b {{ font-size:14px; }}
  .pill-list {{ display:flex; flex-wrap:wrap; gap:5px; margin-top:4px; }}
  .pill {{
    font-size:11px; padding:3px 7px; border-radius:6px; background:var(--chip);
    border:1px solid var(--border); cursor:pointer; word-break:break-all;
  }}
  .pill:hover {{ border-color:var(--accent); }}
  .cycle-alert {{ color:var(--danger); border-color:rgba(251,113,133,0.45); background:rgba(251,113,133,0.10); font-weight:600; }}
  .legend {{
    position:absolute; left:12px; bottom:12px; background:var(--panel); border:1px solid var(--border);
    border-radius:10px; padding:8px 12px; font-size:11px; display:flex; gap:10px; flex-wrap:wrap; max-width:65%;
  }}
  .legend-item {{ display:flex; align-items:center; gap:5px; }}
  .swatch {{ width:9px; height:9px; border-radius:50%; }}
  @media (max-width:780px) {{ aside {{ width:250px; }} }}
</style>
</head>
<body>
<header>
  <div class="brand"><span class="brand-dot"></span><span>Code Atlas · {repo_name}</span></div>
  <div class="stats" id="summaryStats"></div>
  <div class="controls">
    <input type="search" id="searchBox" placeholder="Filter file or symbol...">
    <button class="btn active" data-filter="all">All</button>
    <button class="btn" data-filter="hubs">Hubs</button>
    <button class="btn" data-filter="hotspots">Hotspots</button>
    <button class="btn" data-filter="cycles">Cycles</button>
    <button class="btn" id="resetBtn">Fit</button>
    <button class="btn" id="themeBtn">Theme</button>
    <a class="btn pro-badge" href="https://github.com/gurodino/code-atlas/blob/main/COMMERCIAL.md" target="_blank" rel="noopener">Team / CI</a>
  </div>
</header>
<main>
  <canvas id="graphCanvas"></canvas>
  <div class="legend" id="legendBar"></div>
  <aside id="inspector"></aside>
</main>
<script>
const DATA = {payload};
const PALETTE = ["#38bdf8","#34d399","#a78bfa","#fbbf24","#f472b6","#fb923c","#2dd4bf","#60a5fa","#e879f9","#a3e635"];
const groups = [...new Set(DATA.nodes.map(n => n.group))];
const groupColor = Object.fromEntries(groups.map((g, i) => [g, PALETTE[i % PALETTE.length]]));

document.getElementById("summaryStats").innerHTML = `
  <span>Files: <strong>${{DATA.summary.totalFiles}}</strong></span>
  <span>Edges: <strong>${{DATA.summary.totalEdges}}</strong></span>
  <span>LOC: <strong>${{DATA.summary.totalLoc.toLocaleString()}}</strong></span>
  <span>Cycles: <strong style="color:${{DATA.summary.cycleCount ? 'var(--danger)' : 'var(--ok)'}}">${{DATA.summary.cycleCount}}</strong></span>
`;
document.getElementById("legendBar").innerHTML = groups.slice(0, 10).map(g =>
  `<div class="legend-item"><span class="swatch" style="background:${{groupColor[g]}}"></span><span>${{g}}</span></div>`
).join("");

const canvas = document.getElementById("graphCanvas"), ctx = canvas.getContext("2d");
let W = 800, H = 600, dpr = window.devicePixelRatio || 1;
let cam = {{x:0, y:0, k:1}}, filterMode = "all", query = "", selected = null, hovered = null, dragging = null, panning = false, panStart = {{x:0,y:0}};

const nodeById = new Map();
const nodes = DATA.nodes.map((n, idx) => {{
  const angle = (idx / Math.max(1, DATA.nodes.length)) * Math.PI * 2;
  const ring = 90 + (groups.indexOf(n.group) * 35) + (idx % 7) * 14;
  const obj = {{ ...n, x: Math.cos(angle)*ring, y: Math.sin(angle)*ring, vx:0, vy:0,
    r: Math.max(5.5, Math.min(20, 5 + Math.sqrt(n.fanIn * 3 + n.loc / 80))) }};
  nodeById.set(n.id, obj);
  return obj;
}});
const edges = DATA.edges.map(e => ({{
  source: nodeById.get(e.source), target: nodeById.get(e.target),
  inCycle: nodeById.get(e.source)?.inCycle && nodeById.get(e.target)?.inCycle
}})).filter(e => e.source && e.target);

function resize() {{
  W = canvas.clientWidth; H = canvas.clientHeight;
  canvas.width = W * dpr; canvas.height = H * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}}
window.addEventListener("resize", resize); resize();

function isVisible(n) {{
  if (filterMode === "hubs" && n.fanIn < 2) return false;
  if (filterMode === "hotspots" && n.hotspotScore < 45) return false;
  if (filterMode === "cycles" && !n.inCycle) return false;
  if (query) {{
    const q = query.toLowerCase();
    const symMatch = (n.symbols || []).some(s => s.toLowerCase().includes(q));
    if (!n.id.toLowerCase().includes(q) && !symMatch) return false;
  }}
  return true;
}}

let alpha = 1.0;
function tick() {{
  if (alpha > 0.015) {{
    const vis = nodes.filter(isVisible);
    for (let i = 0; i < vis.length; i++) {{
      const a = vis[i];
      a.vx += (-a.x * 0.008) * alpha; a.vy += (-a.y * 0.008) * alpha;
      for (let j = i + 1; j < vis.length; j++) {{
        const b = vis[j], dx = b.x - a.x, dy = b.y - a.y, d2 = dx*dx + dy*dy + 1;
        if (d2 < 36000) {{ const f = (520 / d2) * alpha; a.vx -= dx*f; a.vy -= dy*f; b.vx += dx*f; b.vy += dy*f; }}
      }}
    }}
    for (const e of edges) {{
      if (!isVisible(e.source) || !isVisible(e.target)) continue;
      const dx = e.target.x - e.source.x, dy = e.target.y - e.source.y, dist = Math.hypot(dx, dy) || 1;
      const force = ((dist - 88) * 0.025) * alpha, fx = (dx/dist)*force, fy = (dy/dist)*force;
      e.source.vx += fx; e.source.vy += fy; e.target.vx -= fx; e.target.vy -= fy;
    }}
    for (const n of vis) {{
      if (n === dragging) continue;
      n.vx *= 0.78; n.vy *= 0.78; n.x += n.vx; n.y += n.vy;
    }}
    alpha *= 0.985;
  }}
  draw(); requestAnimationFrame(tick);
}}

const worldToScreen = (x, y) => ({{ x: W/2 + (x + cam.x)*cam.k, y: H/2 + (y + cam.y)*cam.k }});
const screenToWorld = (sx, sy) => ({{ x: (sx - W/2)/cam.k - cam.x, y: (sy - H/2)/cam.k - cam.y }});

function draw() {{
  ctx.clearRect(0, 0, W, H);
  const styles = getComputedStyle(document.documentElement);
  const edgeCol = styles.getPropertyValue("--edge").trim(), textCol = styles.getPropertyValue("--text").trim();
  const neighborSet = new Set(), focus = selected || hovered;
  if (focus) {{ neighborSet.add(focus.id); focus.imports.forEach(id => neighborSet.add(id)); focus.dependents.forEach(id => neighborSet.add(id)); }}

  for (const e of edges) {{
    if (!isVisible(e.source) || !isVisible(e.target)) continue;
    const p1 = worldToScreen(e.source.x, e.source.y), p2 = worldToScreen(e.target.x, e.target.y);
    const active = focus && (e.source === focus || e.target === focus);
    ctx.beginPath(); ctx.moveTo(p1.x, p1.y); ctx.lineTo(p2.x, p2.y);
    ctx.strokeStyle = e.inCycle ? "#fb7185" : (active ? "#38bdf8" : edgeCol);
    ctx.globalAlpha = focus && !active ? 0.14 : 0.85;
    ctx.lineWidth = active ? 2.1 : (e.inCycle ? 1.7 : 1.0); ctx.stroke();
    const ang = Math.atan2(p2.y - p1.y, p2.x - p1.x), tr = e.target.r * cam.k + 3;
    const ax = p2.x - Math.cos(ang)*tr, ay = p2.y - Math.sin(ang)*tr;
    ctx.beginPath(); ctx.moveTo(ax, ay);
    ctx.lineTo(ax - 6*Math.cos(ang - 0.4), ay - 6*Math.sin(ang - 0.4));
    ctx.lineTo(ax - 6*Math.cos(ang + 0.4), ay - 6*Math.sin(ang + 0.4));
    ctx.closePath(); ctx.fillStyle = ctx.strokeStyle; ctx.fill();
  }}
  ctx.globalAlpha = 1;
  for (const n of nodes) {{
    if (!isVisible(n)) continue;
    const p = worldToScreen(n.x, n.y), r = n.r * cam.k;
    ctx.globalAlpha = (focus && !neighborSet.has(n.id)) ? 0.20 : 1.0;
    ctx.beginPath(); ctx.arc(p.x, p.y, r, 0, Math.PI * 2);
    ctx.fillStyle = groupColor[n.group] || "#38bdf8"; ctx.fill();
    if (n.inCycle || n === selected) {{
      ctx.lineWidth = n === selected ? 3 : 2; ctx.strokeStyle = n.inCycle ? "#fb7185" : "#ffffff"; ctx.stroke();
    }}
    if (cam.k > 0.72 || n.fanIn >= 3 || n === selected || n === hovered) {{
      ctx.font = `${{n === selected ? "600 " : ""}}11px Inter, sans-serif`;
      ctx.fillStyle = textCol; ctx.fillText(n.label, p.x + r + 5, p.y + 3.5);
    }}
  }}
  ctx.globalAlpha = 1;
}}

function pickNode(sx, sy) {{
  const w = screenToWorld(sx, sy);
  for (let i = nodes.length - 1; i >= 0; i--) {{
    const n = nodes[i];
    if (isVisible(n) && Math.hypot(n.x - w.x, n.y - w.y) <= n.r + 4 / cam.k) return n;
  }}
  return null;
}}

canvas.addEventListener("pointerdown", ev => {{
  const rect = canvas.getBoundingClientRect(), hit = pickNode(ev.clientX - rect.left, ev.clientY - rect.top);
  if (hit) {{ dragging = hit; selected = hit; renderInspector(); }}
  else {{ panning = true; panStart = {{x: ev.clientX, y: ev.clientY}}; }}
}});
window.addEventListener("pointermove", ev => {{
  const rect = canvas.getBoundingClientRect(), sx = ev.clientX - rect.left, sy = ev.clientY - rect.top;
  if (dragging) {{ const w = screenToWorld(sx, sy); dragging.x = w.x; dragging.y = w.y; alpha = Math.max(alpha, 0.22); }}
  else if (panning) {{ cam.x += (ev.clientX - panStart.x)/cam.k; cam.y += (ev.clientY - panStart.y)/cam.k; panStart = {{x: ev.clientX, y: ev.clientY}}; }}
  else {{ hovered = pickNode(sx, sy); }}
}});
window.addEventListener("pointerup", () => {{ dragging = null; panning = false; }});
canvas.addEventListener("wheel", ev => {{
  ev.preventDefault(); cam.k = Math.max(0.25, Math.min(3.5, cam.k * (ev.deltaY < 0 ? 1.12 : 0.89)));
}}, {{passive: false}});

window.selectById = id => {{ const n = nodeById.get(id); if (n) {{ selected = n; cam.x = -n.x; cam.y = -n.y; renderInspector(); }} }};

function renderInspector() {{
  const el = document.getElementById("inspector");
  if (!selected) {{
    const hubs = DATA.topHubs.slice(0, 5).map(h => `<span class="pill" onclick="selectById('${{h.id}}')">${{h.id}} (in:${{h.fanIn}})</span>`).join("");
    const spots = DATA.topHotspots.slice(0, 5).map(h => `<span class="pill" onclick="selectById('${{h.id}}')">${{h.id}} (${{h.hotspotScore}})</span>`).join("");
    el.innerHTML = `<div class="card"><h3>Repository Overview</h3><p style="color:var(--muted);line-height:1.45">Click any node to inspect imports, dependents, symbols, and circular dependency alerts.</p></div>
      <div class="card"><h3>Top Architectural Hubs</h3><div class="pill-list">${{hubs || "None"}}</div></div>
      <div class="card"><h3>Top Churn Hotspots</h3><div class="pill-list">${{spots || "None"}}</div></div>`;
    return;
  }}
  const n = selected;
  el.innerHTML = `<div class="card ${{n.inCycle ? 'cycle-alert' : ''}}">
      <h3>${{n.language}} · ${{n.group}}</h3>
      <div style="font-weight:700;word-break:break-all;margin-bottom:6px">${{n.id}}</div>
      ${{n.inCycle ? '<div>Circular Dependency Participant</div>' : ''}}
      <button class="btn" style="margin-top:6px" onclick="selected=null;renderInspector()">Clear Selection</button>
    </div>
    <div class="card"><h3>Architecture Metrics</h3><div class="metric-grid">
      <div class="metric"><span>Lines of Code</span><b>${{n.loc}}</b></div>
      <div class="metric"><span>Hotspot Score</span><b>${{n.hotspotScore}}</b></div>
      <div class="metric"><span>Fan-In</span><b>${{n.fanIn}}</b></div>
      <div class="metric"><span>Fan-Out</span><b>${{n.fanOut}}</b></div>
      <div class="metric"><span>Instability</span><b>${{n.instability}}</b></div>
      <div class="metric"><span>Git Commits</span><b>${{n.commits}}</b></div>
    </div></div>
    <div class="card"><h3>Dependents (${{n.dependents.length}})</h3><div class="pill-list">${{n.dependents.map(d => `<span class="pill" onclick="selectById('${{d}}')">${{d}}</span>`).join("") || '<span style="color:var(--muted)">None</span>'}}</div></div>
    <div class="card"><h3>Imports (${{n.imports.length}})</h3><div class="pill-list">${{n.imports.map(d => `<span class="pill" onclick="selectById('${{d}}')">${{d}}</span>`).join("") || '<span style="color:var(--muted)">Leaf module</span>'}}</div></div>
    <div class="card"><h3>Top Symbols (${{n.symbols.length}})</h3><div class="pill-list">${{n.symbols.map(s => `<span class="pill">${{s}}</span>`).join("") || '<span style="color:var(--muted)">None</span>'}}</div></div>`;
}}

document.querySelectorAll("[data-filter]").forEach(btn => btn.addEventListener("click", () => {{
  document.querySelectorAll("[data-filter]").forEach(b => b.classList.remove("active"));
  btn.classList.add("active"); filterMode = btn.dataset.filter; alpha = 0.6;
}}));
document.getElementById("searchBox").addEventListener("input", e => {{ query = e.target.value.trim(); }});
document.getElementById("resetBtn").addEventListener("click", () => {{ cam = {{x:0,y:0,k:1}}; alpha = 0.5; }});
document.getElementById("themeBtn").addEventListener("click", () => {{
  const r = document.documentElement; r.dataset.theme = r.dataset.theme === "dark" ? "light" : "dark";
}});
renderInspector(); tick();
</script>
</body>
</html>
"""
