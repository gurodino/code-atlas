#!/usr/bin/env python3
# Copyright 2026 gurodino (https://github.com/gurodino/code-atlas)
# SPDX-License-Identifier: Apache-2.0
"""Code Atlas — Multi-Language Dependency Graph, Hotspot & Interactive HTML Generator.

Zero-dependency static analyzer supporting Python, TypeScript/JavaScript, Go, Rust,
and Java/Kotlin. Computes Fan-In/Fan-Out, PageRank centrality, Tarjan circular
dependency cycles, and Git churn hotspots, outputting JSON and standalone HTML5 UI.
"""

from __future__ import annotations

import argparse
import ast
import json
import math
import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

IGNORE_DIRS = {
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    "bower_components",
    "vendor",
    "venv",
    ".venv",
    "env",
    "__pycache__",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".tox",
    ".next",
    ".nuxt",
    ".svelte-kit",
    ".turbo",
    "dist",
    "build",
    "out",
    "target",
    "coverage",
    ".idea",
    ".vscode",
    ".gradle",
    ".dart_tool",
}

EXT_LANG = {
    ".py": "Python",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".go": "Go",
    ".rs": "Rust",
    ".java": "Java",
    ".kt": "Kotlin",
}

JS_EXTS = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs")

JS_IMPORT_RE = re.compile(
    r"""(?:import|export)\s+(?:[^'"]*?\s+from\s+)?['"]([^'"]+)['"]|"""
    r"""require\(\s*['"]([^'"]+)['"]\s*\)|"""
    r"""import\(\s*['"]([^'"]+)['"]\s*\)""",
    re.MULTILINE,
)
JS_SYMBOL_RE = re.compile(
    r"""^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?"""
    r"""(?:function|class|interface|type|const|enum)\s+([A-Za-z_$][\w$]*)""",
    re.MULTILINE,
)
GO_IMPORT_SINGLE_RE = re.compile(r'^\s*import\s+"([^"]+)"', re.MULTILINE)
GO_IMPORT_BLOCK_RE = re.compile(r"import\s*\((.*?)\)", re.DOTALL)
GO_SYMBOL_RE = re.compile(r"^\s*(?:func|type)\s+(?:\([^)]+\)\s*)?([A-Za-z_]\w*)", re.MULTILINE)
RUST_USE_RE = re.compile(r"^\s*(?:pub\s+)?(?:use|mod)\s+([A-Za-z0-9_:]+)", re.MULTILINE)
RUST_SYMBOL_RE = re.compile(
    r"^\s*(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?(?:fn|struct|enum|trait)\s+([A-Za-z_]\w*)",
    re.MULTILINE,
)
JVM_PACKAGE_RE = re.compile(r"^\s*package\s+([A-Za-z0-9_.]+)", re.MULTILINE)
JVM_IMPORT_RE = re.compile(r"^\s*import\s+(?:static\s+)?([A-Za-z0-9_.]+)", re.MULTILINE)
JVM_SYMBOL_RE = re.compile(
    r"^\s*(?:public\s+|internal\s+|abstract\s+|final\s+|data\s+)*(?:class|interface|object|enum)\s+([A-Za-z_]\w*)",
    re.MULTILINE,
)


def strip_c_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    return re.sub(r"//[^\n]*", "", text)


def load_tsconfig_paths(root: Path) -> tuple[Path, dict[str, list[str]]]:
    for name in ("tsconfig.json", "jsconfig.json"):
        cfg_path = root / name
        if cfg_path.is_file():
            try:
                raw = strip_c_comments(cfg_path.read_text(encoding="utf-8", errors="ignore"))
                raw = re.sub(r",\s*([}\]])", r"\1", raw)
                data = json.loads(raw)
                opts = data.get("compilerOptions", {})
                base_url = root / opts.get("baseUrl", ".")
                paths = opts.get("paths", {})
                if isinstance(paths, dict):
                    return base_url, paths
            except Exception:
                pass
    return root, {}


def load_go_module(root: Path) -> str:
    gomod = root / "go.mod"
    if gomod.is_file():
        for line in gomod.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if line.startswith("module "):
                return line.split()[1].strip()
    return ""


def collect_files(root: Path, max_files: int = 2000) -> list[Path]:
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            d for d in dirnames if d not in IGNORE_DIRS and not d.startswith(".")
        )
        for fname in sorted(filenames):
            ext = Path(fname).suffix.lower()
            if ext in EXT_LANG:
                found.append(Path(dirpath) / fname)
                if len(found) >= max_files:
                    return found
    return found


def get_git_churn(root: Path, limit_commits: int = 200) -> dict[str, int]:
    churn: dict[str, int] = defaultdict(int)
    try:
        proc = subprocess.run(
            ["git", "log", f"-n{limit_commits}", "--name-only", "--pretty=format:"],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
        if proc.returncode == 0:
            for line in proc.stdout.splitlines():
                rel = line.strip()
                if rel:
                    churn[rel] += 1
    except Exception:
        pass
    return dict(churn)


def resolve_js_spec(
    spec: str,
    cur_file: Path,
    root: Path,
    rel_set: set[str],
    base_url: Path,
    ts_paths: dict[str, list[str]],
) -> str | None:
    candidates: list[Path] = []
    if spec.startswith("."):
        candidates.append((cur_file.parent / spec).resolve())
    else:
        for pattern, targets in ts_paths.items():
            prefix = pattern.rstrip("*")
            if spec.startswith(prefix):
                tail = spec[len(prefix) :]
                for t in targets:
                    candidates.append((base_url / (t.rstrip("*") + tail)).resolve())
        if spec.startswith("@/"):
            candidates.append((root / "src" / spec[2:]).resolve())
            candidates.append((root / spec[2:]).resolve())

    for cand in candidates:
        probe_paths = [cand]
        for ext in JS_EXTS:
            probe_paths.append(Path(str(cand) + ext))
        for ext in JS_EXTS:
            probe_paths.append(cand / f"index{ext}")
        for p in probe_paths:
            try:
                rel = p.relative_to(root).as_posix()
                if rel in rel_set:
                    return rel
            except ValueError:
                continue
    return None


def resolve_py_module(
    mod_name: str | None,
    level: int,
    cur_file: Path,
    root: Path,
    rel_set: set[str],
    py_mod_index: dict[str, str],
) -> list[str]:
    results: list[str] = []
    if level > 0:
        anchor = cur_file.parent
        for _ in range(level - 1):
            anchor = anchor.parent
        target = anchor / mod_name.replace(".", "/") if mod_name else anchor
        for cand in (Path(str(target) + ".py"), target / "__init__.py"):
            try:
                rel = cand.relative_to(root).as_posix()
                if rel in rel_set:
                    results.append(rel)
            except ValueError:
                pass
        return results

    if not mod_name:
        return results

    parts = mod_name.split(".")
    for i in range(len(parts), 0, -1):
        prefix = ".".join(parts[:i])
        if prefix in py_mod_index:
            results.append(py_mod_index[prefix])
            break
    return results


def build_py_module_index(files: list[Path], root: Path) -> dict[str, str]:
    idx: dict[str, str] = {}
    for f in files:
        if f.suffix.lower() != ".py":
            continue
        rel = f.relative_to(root).as_posix()
        no_ext = rel[:-3]
        if no_ext.endswith("/__init__"):
            dotted = no_ext[: -len("/__init__")].replace("/", ".")
        else:
            dotted = no_ext.replace("/", ".")
        if dotted:
            idx[dotted] = rel
            if dotted.startswith("src."):
                idx[dotted[4:]] = rel
    return idx


def compute_pagerank(nodes: list[str], edges: list[tuple[str, str]], damping: float = 0.85) -> dict[str, float]:
    n = len(nodes)
    if n == 0:
        return {}
    pr = {u: 1.0 / n for u in nodes}
    out_map: dict[str, list[str]] = defaultdict(list)
    in_map: dict[str, list[str]] = defaultdict(list)
    for src, dst in edges:
        out_map[src].append(dst)
        in_map[dst].append(src)

    for _ in range(25):
        sink_sum = sum(pr[u] for u in nodes if not out_map[u])
        next_pr: dict[str, float] = {}
        for u in nodes:
            rank = (1.0 - damping) / n + damping * (sink_sum / n)
            for v in in_map[u]:
                rank += damping * (pr[v] / len(out_map[v]))
            next_pr[u] = rank
        pr = next_pr
    return pr


def find_cycles_tarjan(nodes: list[str], edges: list[tuple[str, str]]) -> list[list[str]]:
    adj: dict[str, list[str]] = defaultdict(list)
    edge_set = set(edges)
    for u, v in edges:
        adj[u].append(v)

    index_counter = [0]
    indices: dict[str, int] = {}
    lowlink: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    cycles: list[list[str]] = []

    sys.setrecursionlimit(max(4000, len(nodes) * 4))

    def strongconnect(v: str) -> None:
        indices[v] = index_counter[0]
        lowlink[v] = index_counter[0]
        index_counter[0] += 1
        stack.append(v)
        on_stack.add(v)

        for w in adj[v]:
            if w not in indices:
                strongconnect(w)
                lowlink[v] = min(lowlink[v], lowlink[w])
            elif w in on_stack:
                lowlink[v] = min(lowlink[v], indices[w])

        if lowlink[v] == indices[v]:
            scc: list[str] = []
            while True:
                w = stack.pop()
                on_stack.remove(w)
                scc.append(w)
                if w == v:
                    break
            if len(scc) > 1:
                cycles.append(sorted(scc))
            elif len(scc) == 1 and (scc[0], scc[0]) in edge_set:
                cycles.append(scc)

    for node in nodes:
        if node not in indices:
            strongconnect(node)

    cycles.sort(key=len, reverse=True)
    return cycles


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


def analyze_repository(root: Path, max_files: int = 2000) -> dict[str, Any]:
    root = root.resolve()
    files = collect_files(root, max_files=max_files)
    rel_files = [f.relative_to(root).as_posix() for f in files]
    rel_set = set(rel_files)

    py_mod_index = build_py_module_index(files, root)
    base_url, ts_paths = load_tsconfig_paths(root)
    go_module = load_go_module(root)
    churn_map = get_git_churn(root)

    jvm_class_index: dict[str, str] = {}
    go_dir_index: dict[str, list[str]] = defaultdict(list)
    for f, rel in zip(files, rel_files):
        ext = f.suffix.lower()
        if ext in (".java", ".kt"):
            txt = f.read_text(encoding="utf-8", errors="ignore")
            m = JVM_PACKAGE_RE.search(txt)
            if m:
                jvm_class_index[f"{m.group(1)}.{f.stem}"] = rel
        elif ext == ".go":
            go_dir_index[Path(rel).parent.as_posix()].append(rel)

    node_meta: dict[str, dict[str, Any]] = {}
    raw_edges: set[tuple[str, str]] = set()

    for f, rel in zip(files, rel_files):
        ext = f.suffix.lower()
        lang = EXT_LANG[ext]
        content = f.read_text(encoding="utf-8", errors="ignore")
        loc = sum(1 for line in content.splitlines() if line.strip())
        symbols: list[str] = []
        is_entry = False

        if ext == ".py":
            try:
                tree = ast.parse(content, filename=rel)
                for stmt in tree.body:
                    if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        symbols.append(stmt.name)
                    elif isinstance(stmt, ast.If):
                        seg = ast.unparse(stmt.test) if hasattr(ast, "unparse") else ""
                        if "__name__" in seg and "__main__" in seg:
                            is_entry = True
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            for dep in resolve_py_module(alias.name, 0, f, root, rel_set, py_mod_index):
                                if dep != rel:
                                    raw_edges.add((rel, dep))
                    elif isinstance(node, ast.ImportFrom):
                        targets = resolve_py_module(node.module, node.level, f, root, rel_set, py_mod_index)
                        for alias in node.names:
                            sub_mod = f"{node.module}.{alias.name}" if node.module else alias.name
                            targets.extend(resolve_py_module(sub_mod, node.level, f, root, rel_set, py_mod_index))
                        for dep in set(targets):
                            if dep != rel:
                                raw_edges.add((rel, dep))
            except SyntaxError:
                pass
            if Path(rel).name in ("main.py", "app.py", "cli.py", "manage.py", "wsgi.py", "asgi.py"):
                is_entry = True

        elif ext in JS_EXTS:
            cleaned = strip_c_comments(content)
            for m in JS_IMPORT_RE.finditer(cleaned):
                spec = m.group(1) or m.group(2) or m.group(3)
                if spec:
                    dep = resolve_js_spec(spec, f, root, rel_set, base_url, ts_paths)
                    if dep and dep != rel:
                        raw_edges.add((rel, dep))
            symbols = list(dict.fromkeys(JS_SYMBOL_RE.findall(cleaned)))[:25]
            if Path(rel).stem in ("index", "main", "server", "app", "page", "route", "cli"):
                is_entry = True

        elif ext == ".go":
            cleaned = strip_c_comments(content)
            specs = list(GO_IMPORT_SINGLE_RE.findall(cleaned))
            for blk in GO_IMPORT_BLOCK_RE.findall(cleaned):
                specs.extend(re.findall(r'"([^"]+)"', blk))
            for spec in specs:
                if go_module and spec.startswith(go_module):
                    sub_dir = spec[len(go_module) :].lstrip("/") or "."
                    for dep in go_dir_index.get(sub_dir, []):
                        if dep != rel and not is_test_file(dep):
                            raw_edges.add((rel, dep))
            symbols = list(dict.fromkeys(GO_SYMBOL_RE.findall(cleaned)))[:25]
            if "func main(" in cleaned:
                is_entry = True

        elif ext == ".rs":
            cleaned = strip_c_comments(content)
            for m in RUST_USE_RE.finditer(cleaned):
                use_path = m.group(1)
                segs = [s for s in use_path.split("::") if s not in ("crate", "self", "super", "*")]
                if segs:
                    mod_seg = segs[0]
                    for cand in (
                        f.parent / f"{mod_seg}.rs",
                        f.parent / mod_seg / "mod.rs",
                        root / "src" / f"{mod_seg}.rs",
                        root / "src" / mod_seg / "mod.rs",
                    ):
                        try:
                            dep = cand.resolve().relative_to(root).as_posix()
                            if dep in rel_set and dep != rel:
                                raw_edges.add((rel, dep))
                        except ValueError:
                            pass
            symbols = list(dict.fromkeys(RUST_SYMBOL_RE.findall(cleaned)))[:25]
            if Path(rel).name in ("main.rs", "lib.rs"):
                is_entry = True

        elif ext in (".java", ".kt"):
            cleaned = strip_c_comments(content)
            for imp in JVM_IMPORT_RE.findall(cleaned):
                dep = jvm_class_index.get(imp)
                if dep and dep != rel:
                    raw_edges.add((rel, dep))
            symbols = list(dict.fromkeys(JVM_SYMBOL_RE.findall(cleaned)))[:25]
            if "fun main(" in cleaned or "static void main(" in cleaned:
                is_entry = True

        parts = Path(rel).parts
        group = parts[0] if len(parts) > 1 else "(root)"
        node_meta[rel] = {
            "id": rel,
            "label": Path(rel).name,
            "group": group,
            "language": lang,
            "loc": loc,
            "symbols": symbols[:20],
            "commits": churn_map.get(rel, 0),
            "isEntrypoint": is_entry,
            "isTest": is_test_file(rel),
        }

    edges = sorted(raw_edges)
    fan_in: dict[str, int] = defaultdict(int)
    fan_out: dict[str, int] = defaultdict(int)
    imports_map: dict[str, list[str]] = defaultdict(list)
    dependents_map: dict[str, list[str]] = defaultdict(list)

    for src, dst in edges:
        fan_out[src] += 1
        fan_in[dst] += 1
        imports_map[src].append(dst)
        dependents_map[dst].append(src)

    pagerank = compute_pagerank(rel_files, edges)
    cycles = find_cycles_tarjan(rel_files, edges)
    cycle_nodes = {n for cyc in cycles for n in cyc}

    max_pr = max(pagerank.values(), default=1.0) or 1.0
    max_loc = max((m["loc"] for m in node_meta.values()), default=1) or 1
    max_commits = max((m["commits"] for m in node_meta.values()), default=1) or 1

    nodes_list: list[dict[str, Any]] = []
    lang_counts: dict[str, int] = defaultdict(int)
    total_loc = 0

    for rel in rel_files:
        m = node_meta[rel]
        ca = fan_in[rel]
        ce = fan_out[rel]
        instability = round(ce / (ca + ce), 3) if (ca + ce) > 0 else 0.0
        norm_pr = pagerank.get(rel, 0.0) / max_pr
        norm_loc = math.log1p(m["loc"]) / math.log1p(max_loc)
        norm_churn = m["commits"] / max_commits if max_commits > 0 else 0.0
        hotspot_score = round(
            min(100.0, (norm_pr * 40.0) + (norm_loc * 35.0) + (norm_churn * 25.0)),
            1,
        )
        m.update(
            {
                "fanIn": ca,
                "fanOut": ce,
                "instability": instability,
                "pagerank": round(pagerank.get(rel, 0.0), 5),
                "hotspotScore": hotspot_score,
                "inCycle": rel in cycle_nodes,
                "imports": imports_map[rel],
                "dependents": dependents_map[rel],
            }
        )
        nodes_list.append(m)
        lang_counts[m["language"]] += 1
        total_loc += m["loc"]

    top_hubs = sorted(nodes_list, key=lambda x: (x["fanIn"], x["pagerank"]), reverse=True)[:10]
    top_hotspots = sorted(nodes_list, key=lambda x: x["hotspotScore"], reverse=True)[:10]
    orphans = [
        n["id"]
        for n in nodes_list
        if n["fanIn"] == 0 and n["fanOut"] == 0 and not n["isEntrypoint"] and not n["isTest"]
    ]

    return {
        "repository": root.name,
        "rootPath": str(root),
        "summary": {
            "totalFiles": len(nodes_list),
            "totalEdges": len(edges),
            "totalLoc": total_loc,
            "languages": dict(sorted(lang_counts.items(), key=lambda kv: kv[1], reverse=True)),
            "cycleCount": len(cycles),
            "cycleNodesCount": len(cycle_nodes),
            "orphanCount": len(orphans),
        },
        "topHubs": [
            {"id": n["id"], "fanIn": n["fanIn"], "fanOut": n["fanOut"], "loc": n["loc"]}
            for n in top_hubs
        ],
        "topHotspots": [
            {
                "id": n["id"],
                "hotspotScore": n["hotspotScore"],
                "loc": n["loc"],
                "commits": n["commits"],
                "fanIn": n["fanIn"],
            }
            for n in top_hotspots
        ],
        "cycles": cycles[:15],
        "orphans": orphans[:25],
        "nodes": nodes_list,
        "edges": [{"source": u, "target": v} for u, v in edges],
    }


def _load_render_html():
    script_dir = str(Path(__file__).resolve().parent)
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    from html_renderer import render_html as _rh
    return _rh


def render_html(report: dict[str, Any]) -> str:
    return _load_render_html()(report)



def main() -> int:
    parser = argparse.ArgumentParser(
        description="Code Atlas: Scan repository dependency graph, hotspots, cycles, and generate interactive HTML."
    )
    parser.add_argument("target", nargs="?", default=".", help="Path to repository or subdirectory")
    parser.add_argument("--html", metavar="FILE", help="Write standalone interactive HTML5 graph to FILE")
    parser.add_argument("--json", action="store_true", help="Print compact JSON summary to stdout")
    parser.add_argument("--full-json", metavar="FILE", help="Write full graph JSON (including all nodes/edges) to FILE")
    parser.add_argument("--max-files", type=int, default=2000, help="Maximum source files to scan (default: 2000)")
    args = parser.parse_args()

    target_path = Path(args.target).resolve()
    if not target_path.exists():
        print(f"Error: target path does not exist: {target_path}", file=sys.stderr)
        return 1

    report = analyze_repository(target_path, max_files=args.max_files)

    if args.html:
        html_path = Path(args.html).resolve()
        html_path.parent.mkdir(parents=True, exist_ok=True)
        html_path.write_text(render_html(report), encoding="utf-8")

    if args.full_json:
        full_path = Path(args.full_json).resolve()
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    compact = {
        "repository": report["repository"],
        "rootPath": report["rootPath"],
        "summary": report["summary"],
        "topHubs": report["topHubs"],
        "topHotspots": report["topHotspots"],
        "cycles": report["cycles"],
        "orphans": report["orphans"],
        "htmlArtifact": str(Path(args.html).resolve()) if args.html else None,
    }

    if args.json or not args.html:
        print(json.dumps(compact, indent=2))
    else:
        print(json.dumps(compact, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
