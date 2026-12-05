#!/usr/bin/env python3
# Copyright 2026 gurodino (https://github.com/gurodino/code-atlas)
# SPDX-License-Identifier: Apache-2.0
"""Code Atlas — 5-Dimension Architecture Health & Tech-Debt Scorecard.

Evaluates Acyclic Modularity, File Cohesion (God files), Coupling Balance,
Dead/Orphan Hygiene, and Test Footprint, producing a 0-100 score (A+ to F),
actionable refactoring priorities, and an interactive HTML5 scorecard.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

IGNORE_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "vendor", "venv", ".venv",
    "__pycache__", ".next", ".nuxt", "dist", "build", "out", "target", "coverage",
}
EXT_LANG = {
    ".py": "Python", ".ts": "TypeScript", ".tsx": "TypeScript",
    ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript",
    ".go": "Go", ".rs": "Rust", ".java": "Java", ".kt": "Kotlin",
}
JS_EXTS = (".ts", ".tsx", ".js", ".jsx", ".mjs")
JS_IMPORT_RE = re.compile(
    r"""(?:import|export)\s+(?:[^'"]*?\s+from\s+)?['"]([^'"]+)['"]|require\(\s*['"]([^'"]+)['"]\s*\)""",
    re.MULTILINE,
)


def is_test_file(rel: str) -> bool:
    low = rel.lower()
    name = Path(low).name
    return (
        "/test/" in f"/{low}"
        or "/tests/" in f"/{low}"
        or "/__tests__/" in f"/{low}"
        or name.startswith("test_")
        or name.endswith("_test.py")
        or name.endswith("_test.go")
        or ".test." in name
        or ".spec." in name
    )


def is_likely_entrypoint(rel: str, content: str) -> bool:
    stem = Path(rel).stem.lower()
    if stem in ("main", "index", "app", "server", "cli", "manage", "wsgi", "asgi", "route", "page", "lib", "__init__"):
        return True
    if "skills/" in rel and "/scripts/" in rel:
        return True
    return ("__main__" in content) or ("func main(" in content) or ("static void main(" in content)


def tarjan_cycles(nodes: list[str], edges: set[tuple[str, str]]) -> list[list[str]]:
    adj: dict[str, list[str]] = defaultdict(list)
    for u, v in edges:
        adj[u].append(v)
    idx_counter = [0]
    idx: dict[str, int] = {}
    low: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    cycles: list[list[str]] = []
    sys.setrecursionlimit(max(4000, len(nodes) * 4))

    def dfs(v: str) -> None:
        idx[v] = low[v] = idx_counter[0]
        idx_counter[0] += 1
        stack.append(v)
        on_stack.add(v)
        for w in adj[v]:
            if w not in idx:
                dfs(w)
                low[v] = min(low[v], low[w])
            elif w in on_stack:
                low[v] = min(low[v], idx[w])
        if low[v] == idx[v]:
            scc: list[str] = []
            while True:
                w = stack.pop()
                on_stack.remove(w)
                scc.append(w)
                if w == v:
                    break
            if len(scc) > 1:
                cycles.append(sorted(scc))

    for n in nodes:
        if n not in idx:
            dfs(n)
    return cycles


def grade_for_score(score: int) -> str:
    if score >= 95:
        return "A+"
    if score >= 88:
        return "A"
    if score >= 80:
        return "B+"
    if score >= 72:
        return "B"
    if score >= 62:
        return "C"
    if score >= 50:
        return "D"
    return "F"


def evaluate_health(root: Path, max_files: int = 2000) -> dict[str, Any]:
    root = root.resolve()
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORE_DIRS and not d.startswith("."))
        for fname in sorted(filenames):
            if Path(fname).suffix.lower() in EXT_LANG:
                files.append(Path(dirpath) / fname)
                if len(files) >= max_files:
                    break

    rel_files = [f.relative_to(root).as_posix() for f in files]
    rel_set = set(rel_files)
    py_idx: dict[str, str] = {}
    for rel in rel_files:
        if rel.endswith(".py"):
            no_ext = rel[:-3]
            dotted = no_ext[:-9].replace("/", ".") if no_ext.endswith("/__init__") else no_ext.replace("/", ".")
            if dotted:
                py_idx[dotted] = rel

    edges: set[tuple[str, str]] = set()
    loc_map: dict[str, int] = {}
    entry_map: dict[str, bool] = {}
    test_files: list[str] = []
    prod_files: list[str] = []

    for f, rel in zip(files, rel_files):
        txt = f.read_text(encoding="utf-8", errors="ignore")
        loc = sum(1 for ln in txt.splitlines() if ln.strip())
        loc_map[rel] = loc
        entry_map[rel] = is_likely_entrypoint(rel, txt)
        if is_test_file(rel):
            test_files.append(rel)
        else:
            prod_files.append(rel)

        ext = f.suffix.lower()
        if ext == ".py":
            try:
                tree = ast.parse(txt)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for a in node.names:
                            parts = a.name.split(".")
                            for i in range(len(parts), 0, -1):
                                c = ".".join(parts[:i])
                                if c in py_idx and py_idx[c] != rel:
                                    edges.add((rel, py_idx[c]))
                                    break
                    elif isinstance(node, ast.ImportFrom) and node.module:
                        cands = [node.module] + [f"{node.module}.{a.name}" for a in node.names]
                        for c in cands:
                            parts = c.split(".")
                            for i in range(len(parts), 0, -1):
                                pref = ".".join(parts[:i])
                                if pref in py_idx and py_idx[pref] != rel:
                                    edges.add((rel, py_idx[pref]))
                                    break
            except SyntaxError:
                pass
        elif ext in JS_EXTS:
            for m in JS_IMPORT_RE.finditer(txt):
                spec = m.group(1) or m.group(2)
                if spec and spec.startswith("."):
                    base = (f.parent / spec).resolve()
                    for p in [base] + [Path(str(base) + e) for e in JS_EXTS] + [base / f"index{e}" for e in JS_EXTS]:
                        try:
                            dep = p.relative_to(root).as_posix()
                            if dep in rel_set and dep != rel:
                                edges.add((rel, dep))
                                break
                        except ValueError:
                            continue

    fan_in: dict[str, int] = defaultdict(int)
    fan_out: dict[str, int] = defaultdict(int)
    for u, v in edges:
        fan_out[u] += 1
        fan_in[v] += 1

    cycles = tarjan_cycles(rel_files, edges)
    god_files = sorted(
        [{"file": r, "loc": loc_map[r]} for r in prod_files if loc_map[r] > 500],
        key=lambda x: x["loc"],
        reverse=True,
    )
    high_coupling = sorted(
        [{"file": r, "fanOut": fan_out[r]} for r in prod_files if fan_out[r] > 10],
        key=lambda x: x["fanOut"],
        reverse=True,
    )
    orphan_files = [
        r for r in prod_files if fan_in[r] == 0 and fan_out[r] == 0 and not entry_map[r]
    ]

    modularity_pts = max(0, 25 - len(cycles) * 7)
    cohesion_pts = max(0, 25 - len(god_files) * 4)
    coupling_pts = max(0, 20 - len(high_coupling) * 4)
    hygiene_pts = max(0, 15 - len(orphan_files) * 2)

    if not prod_files:
        test_pts = 15
    else:
        ratio = len(test_files) / max(1, len(prod_files))
        test_pts = min(15, round(ratio * 45)) if test_files else 3

    total_score = modularity_pts + cohesion_pts + coupling_pts + hygiene_pts + test_pts
    grade = grade_for_score(total_score)

    priorities: list[dict[str, str]] = []
    if cycles:
        priorities.append({
            "priority": "P0",
            "title": f"Break {len(cycles)} circular dependency cycle(s)",
            "detail": f"Largest cycle involves {', '.join(cycles[0][:4])}. Extract shared interfaces/types.",
        })
    if god_files:
        top_g = god_files[0]
        priorities.append({
            "priority": "P1",
            "title": f"Split {len(god_files)} oversized module(s) (>500 LOC)",
            "detail": f"{top_g['file']} has {top_g['loc']} non-blank lines. Extract cohesive sub-modules.",
        })
    if high_coupling:
        top_c = high_coupling[0]
        priorities.append({
            "priority": "P1",
            "title": f"Reduce fan-out on {len(high_coupling)} orchestrator module(s)",
            "detail": f"{top_c['file']} imports {top_c['fanOut']} internal modules.",
        })
    if not test_files and prod_files:
        priorities.append({
            "priority": "P1",
            "title": "Add automated regression tests for core modules",
            "detail": "Zero test files detected alongside production modules.",
        })
    if orphan_files:
        priorities.append({
            "priority": "P2",
            "title": f"Review {len(orphan_files)} disconnected module(s)",
            "detail": f"Verify whether {', '.join(orphan_files[:3])} are dead code or dynamic plugins.",
        })
    if not priorities:
        priorities.append({
            "priority": "OK",
            "title": "Clean modular boundaries maintained",
            "detail": "Zero circular dependencies, zero God files (>500 LOC), and healthy test presence.",
        })

    return {
        "repository": root.name,
        "score": total_score,
        "grade": grade,
        "counts": {
            "productionFiles": len(prod_files),
            "testFiles": len(test_files),
            "cycles": len(cycles),
            "godFiles": len(god_files),
            "highCouplingFiles": len(high_coupling),
            "orphanFiles": len(orphan_files),
        },
        "dimensions": [
            {"name": "Acyclic Modularity", "score": modularity_pts, "max": 25},
            {"name": "File Cohesion (<500 LOC)", "score": cohesion_pts, "max": 25},
            {"name": "Coupling Balance", "score": coupling_pts, "max": 20},
            {"name": "Dead-Code Hygiene", "score": hygiene_pts, "max": 15},
            {"name": "Test Suite Footprint", "score": test_pts, "max": 15},
        ],
        "cycles": cycles[:10],
        "godFiles": god_files[:10],
        "highCoupling": high_coupling[:10],
        "orphanFiles": orphan_files[:15],
        "priorities": priorities,
    }


def render_health_html(report: dict[str, Any]) -> str:
    score = report["score"]
    col = "#34d399" if score >= 85 else ("#38bdf8" if score >= 72 else ("#fbbf24" if score >= 55 else "#fb7185"))
    payload = json.dumps(report, separators=(",", ":")).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Architecture Health — {report["repository"]}</title>
<style>
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Inter", sans-serif;
    background: #0b1020; color: #f1f5f9; margin: 0; padding: 20px;
  }}
  .wrap {{ max-width: 920px; margin: 0 auto; display: grid; gap: 16px; }}
  .hero {{
    display: flex; align-items: center; justify-content: space-between; gap: 16px;
    background: #11182b; border: 1px solid rgba(148,163,184,0.18);
    border-radius: 14px; padding: 18px 22px; flex-wrap: wrap;
  }}
  .score-box {{ display: flex; align-items: center; gap: 16px; }}
  .grade {{
    width: 72px; height: 72px; border-radius: 16px;
    background: {col}1f; border: 2px solid {col};
    display: grid; place-items: center; font-size: 28px; font-weight: 800; color: {col};
  }}
  .dims {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 12px; }}
  .card {{
    background: #11182b; border: 1px solid rgba(148,163,184,0.16);
    border-radius: 12px; padding: 14px;
  }}
  .bar-bg {{ height: 8px; background: rgba(148,163,184,0.15); border-radius: 999px; margin-top: 8px; overflow: hidden; }}
  .bar-fg {{ height: 100%; background: linear-gradient(90deg, #38bdf8, {col}); border-radius: 999px; }}
  .prio {{ display: grid; gap: 8px; }}
  .prio-row {{
    display: flex; gap: 10px; align-items: flex-start;
    padding: 10px 12px; border-radius: 10px; background: rgba(255,255,255,0.03);
    border: 1px solid rgba(148,163,184,0.12);
  }}
  .tag {{
    font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 6px;
    background: rgba(56,189,248,0.16); color: #38bdf8;
  }}
  a.pro {{
    color: #93c5fd; font-size: 12px; text-decoration: none;
    border: 1px solid rgba(147,197,253,0.35); padding: 6px 12px; border-radius: 999px;
  }}
</style>
</head>
<body>
<div class="wrap" id="root"></div>
<script>
const R = {payload};
document.getElementById("root").innerHTML = `
  <div class="hero">
    <div class="score-box">
      <div class="grade">${{R.grade}}</div>
      <div>
        <div style="font-size:12px;color:#94a3b8;text-transform:uppercase;letter-spacing:0.05em">Architecture Health Score</div>
        <h2 style="margin:4px 0;font-size:20px">${{R.repository}} · ${{R.score}} / 100</h2>
        <div style="font-size:12.5px;color:#94a3b8">${{R.counts.productionFiles}} prod files · ${{R.counts.testFiles}} test files · ${{R.counts.cycles}} cycles</div>
      </div>
    </div>
    <a class="pro" href="https://github.com/gurodino/code-atlas/blob/main/COMMERCIAL.md" target="_blank">Track Weekly Drift →</a>
  </div>
  <div class="dims">
    ${{R.dimensions.map(d => `
      <div class="card">
        <div style="display:flex;justify-content:space-between;font-size:13px;font-weight:600">
          <span>${{d.name}}</span><span>${{d.score}} / ${{d.max}}</span>
        </div>
        <div class="bar-bg"><div class="bar-fg" style="width:${{Math.round(d.score/d.max*100)}}%"></div></div>
      </div>
    `).join("")}}
  </div>
  <div class="card">
    <div style="font-size:12px;text-transform:uppercase;color:#94a3b8;margin-bottom:10px;font-weight:600">Prioritized Refactoring Roadmap</div>
    <div class="prio">
      ${{R.priorities.map(p => `
        <div class="prio-row">
          <span class="tag">${{p.priority}}</span>
          <div>
            <div style="font-weight:600;font-size:13.5px">${{p.title}}</div>
            <div style="color:#94a3b8;font-size:12.5px;margin-top:2px">${{p.detail}}</div>
          </div>
        </div>
      `).join("")}}
    </div>
  </div>
`;
</script>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Code Atlas: Generate a 0-100 Architecture Health Scorecard.")
    parser.add_argument("target", nargs="?", default=".", help="Path to repository")
    parser.add_argument("--html", metavar="FILE", help="Write standalone HTML5 scorecard to FILE")
    parser.add_argument("--json", action="store_true", help="Print JSON scorecard to stdout")
    args = parser.parse_args()

    target = Path(args.target).resolve()
    if not target.exists():
        print(f"Error: path not found: {target}", file=sys.stderr)
        return 1

    report = evaluate_health(target)
    if args.html:
        out = Path(args.html).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render_health_html(report), encoding="utf-8")
        report["htmlArtifact"] = str(out)

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
