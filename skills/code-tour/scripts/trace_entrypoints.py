#!/usr/bin/env python3
# Copyright 2026 gurodino (https://github.com/gurodino/code-atlas)
# SPDX-License-Identifier: Apache-2.0
"""Code Atlas — Entrypoint, API Route & Execution Flow Tracer for Code Tours.

Finds CLI commands, HTTP routes (FastAPI, Flask, Express, Next.js, Go, Spring),
and main entrypoints with exact 1-indexed line numbers, then traces downstream
module hops to scaffold onboarding carousels and sequence diagrams.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
from collections import defaultdict, deque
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

PY_ROUTE_RE = re.compile(r'^\s*@[\w.]+\.(get|post|put|delete|patch|route|command)\(\s*[\'"]([^\'"]*)[\'"]')
JS_ROUTE_RE = re.compile(r'\b(?:app|router)\.(get|post|put|delete|patch|use)\(\s*[\'"]([^\'"]+)[\'"]')
NEXT_HANDLER_RE = re.compile(r'^\s*export\s+(?:async\s+)?function\s+(GET|POST|PUT|DELETE|PATCH)\b')
JVM_ROUTE_RE = re.compile(r'^\s*@(GetMapping|PostMapping|PutMapping|DeleteMapping|RequestMapping)\((?:[^)]*?"([^"]*)")?')
GO_ROUTE_RE = re.compile(r'\b(?:HandleFunc|GET|POST|PUT|DELETE)\(\s*"([^"]+)"')
JS_IMPORT_RE = re.compile(
    r"""(?:import|export)\s+(?:[^'"]*?\s+from\s+)?['"]([^'"]+)['"]|require\(\s*['"]([^'"]+)['"]\s*\)""",
    re.MULTILINE,
)


def collect_files(root: Path, max_files: int = 1800) -> list[Path]:
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORE_DIRS and not d.startswith("."))
        for fname in sorted(filenames):
            if Path(fname).suffix.lower() in EXT_LANG:
                found.append(Path(dirpath) / fname)
                if len(found) >= max_files:
                    return found
    return found


def build_forward_graph(root: Path, files: list[Path]) -> dict[str, list[str]]:
    rel_files = [f.relative_to(root).as_posix() for f in files]
    rel_set = set(rel_files)
    py_idx: dict[str, str] = {}
    for rel in rel_files:
        if rel.endswith(".py"):
            no_ext = rel[:-3]
            dotted = no_ext[:-9].replace("/", ".") if no_ext.endswith("/__init__") else no_ext.replace("/", ".")
            if dotted:
                py_idx[dotted] = rel
                if dotted.startswith("src."):
                    py_idx[dotted[4:]] = rel

    fwd: dict[str, list[str]] = defaultdict(list)
    for f, rel in zip(files, rel_files):
        ext = f.suffix.lower()
        txt = f.read_text(encoding="utf-8", errors="ignore")
        deps: list[str] = []
        if ext == ".py":
            try:
                tree = ast.parse(txt)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            parts = alias.name.split(".")
                            for i in range(len(parts), 0, -1):
                                c = ".".join(parts[:i])
                                if c in py_idx and py_idx[c] != rel:
                                    deps.append(py_idx[c])
                                    break
                    elif isinstance(node, ast.ImportFrom) and node.module:
                        cands = [node.module] + [f"{node.module}.{a.name}" for a in node.names]
                        for c in cands:
                            parts = c.split(".")
                            for i in range(len(parts), 0, -1):
                                pref = ".".join(parts[:i])
                                if pref in py_idx and py_idx[pref] != rel:
                                    deps.append(py_idx[pref])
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
                                deps.append(dep)
                                break
                        except ValueError:
                            continue
        fwd[rel] = list(dict.fromkeys(deps))
    return fwd


def trace_hops(start: str, fwd: dict[str, list[str]], max_depth: int = 4) -> list[dict[str, Any]]:
    chain: list[dict[str, Any]] = []
    seen = {start}
    q: deque[tuple[str, int]] = deque([(start, 0)])
    while q and len(chain) < 12:
        cur, depth = q.popleft()
        chain.append({"file": cur, "hop": depth, "callsInto": fwd.get(cur, [])[:6]})
        if depth < max_depth:
            for nxt in fwd.get(cur, []):
                if nxt not in seen:
                    seen.add(nxt)
                    q.append((nxt, depth + 1))
    return chain


def discover_entrypoints(root: Path, query: str | None = None) -> dict[str, Any]:
    root = root.resolve()
    files = collect_files(root)
    fwd = build_forward_graph(root, files)
    entrypoints: list[dict[str, Any]] = []

    for f in files:
        rel = f.relative_to(root).as_posix()
        abs_p = str(f.resolve())
        lines = f.read_text(encoding="utf-8", errors="ignore").splitlines()
        ext = f.suffix.lower()

        for idx, line in enumerate(lines, start=1):
            if ext == ".py":
                m = PY_ROUTE_RE.search(line)
                if m:
                    entrypoints.append({
                        "kind": "HTTP/CLI Decorator",
                        "label": f"{m.group(1).upper()} {m.group(2)}",
                        "file": rel,
                        "absPath": abs_p,
                        "line": idx,
                    })
                elif "__name__" in line and "__main__" in line:
                    entrypoints.append({
                        "kind": "CLI Main",
                        "label": f"python3 {rel}",
                        "file": rel,
                        "absPath": abs_p,
                        "line": idx,
                    })
            elif ext in JS_EXTS:
                m = JS_ROUTE_RE.search(line)
                if m:
                    entrypoints.append({
                        "kind": "Express/Router Endpoint",
                        "label": f"{m.group(1).upper()} {m.group(2)}",
                        "file": rel,
                        "absPath": abs_p,
                        "line": idx,
                    })
                nm = NEXT_HANDLER_RE.search(line)
                if nm and Path(rel).stem == "route":
                    entrypoints.append({
                        "kind": "Next.js Route Handler",
                        "label": f"{nm.group(1)} /{Path(rel).parent.as_posix()}",
                        "file": rel,
                        "absPath": abs_p,
                        "line": idx,
                    })
            elif ext == ".go":
                if line.strip().startswith("func main("):
                    entrypoints.append({"kind": "Go Main", "label": "func main()", "file": rel, "absPath": abs_p, "line": idx})
                gm = GO_ROUTE_RE.search(line)
                if gm:
                    entrypoints.append({"kind": "Go HTTP Route", "label": gm.group(1), "file": rel, "absPath": abs_p, "line": idx})
            elif ext in (".java", ".kt"):
                jm = JVM_ROUTE_RE.search(line)
                if jm:
                    entrypoints.append({
                        "kind": "Spring Route",
                        "label": f"{jm.group(1)} {jm.group(2) or ''}".strip(),
                        "file": rel,
                        "absPath": abs_p,
                        "line": idx,
                    })

    if query:
        q_low = query.lower()
        matched_files = [
            f.relative_to(root).as_posix()
            for f in files
            if q_low in f.relative_to(root).as_posix().lower()
            or q_low in f.read_text(encoding="utf-8", errors="ignore").lower()
        ]
        filtered_eps = [
            ep for ep in entrypoints if q_low in ep["label"].lower() or q_low in ep["file"].lower()
        ]
    else:
        matched_files = []
        filtered_eps = entrypoints

    seed_files = list(dict.fromkeys([ep["file"] for ep in filtered_eps[:5]] + matched_files[:5]))
    tours = [{"seed": sf, "flow": trace_hops(sf, fwd)} for sf in seed_files[:6]]

    return {
        "repository": root.name,
        "rootPath": str(root),
        "query": query,
        "entrypointsCount": len(entrypoints),
        "entrypoints": (filtered_eps or entrypoints)[:25],
        "tracedFlows": tours,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Code Atlas: Discover entrypoints and trace execution flows.")
    parser.add_argument("target", nargs="?", default=".", help="Path to repository")
    parser.add_argument("--query", "-q", default=None, help="Optional feature, route, or symbol keyword to trace")
    args = parser.parse_args()

    target = Path(args.target).resolve()
    if not target.exists():
        print(f"Error: path not found: {target}", file=sys.stderr)
        return 1

    print(json.dumps(discover_entrypoints(target, query=args.query), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
