#!/usr/bin/env python3
# Copyright 2026 gurodino (https://github.com/gurodino/code-atlas)
# SPDX-License-Identifier: Apache-2.0
"""Code Atlas — PR & Git Diff Blast-Radius, Secret Leak & Dependency Risk Analyzer.

Computes reverse-BFS downstream impact (1-hop direct & 2+ hop transitive dependents),
identifies impacted vs. missing test suites, scans added lines for secrets and
destructive SQL, extracts newly added packages to prevent slopsquatting, and
generates an interactive HTML5 Blast-Radius Scorecard.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import subprocess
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
JS_IMPORT_RE = re.compile(
    r"""(?:import|export)\s+(?:[^'"]*?\s+from\s+)?['"]([^'"]+)['"]|require\(\s*['"]([^'"]+)['"]\s*\)""",
    re.MULTILINE,
)

SECRET_PATTERNS = [
    ("AWS Access Key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GitHub Token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36,}\b")),
    ("Google API Key", re.compile(r"\bAIza[0-9A-Za-z\-_]{35}\b")),
    ("Stripe Live Key", re.compile(r"\bsk_live_[0-9a-zA-Z]{24,}\b")),
    ("Private Key Block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
]
DESTRUCTIVE_SQL_RE = re.compile(
    r"\b(?:DROP\s+TABLE|DROP\s+COLUMN|TRUNCATE\s+TABLE)\b", re.IGNORECASE
)
DEP_MANIFESTS = {"package.json", "requirements.txt", "pyproject.toml", "go.mod", "Cargo.toml"}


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


def collect_source_files(root: Path, max_files: int = 2000) -> list[Path]:
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORE_DIRS and not d.startswith("."))
        for fname in sorted(filenames):
            if Path(fname).suffix.lower() in EXT_LANG:
                found.append(Path(dirpath) / fname)
                if len(found) >= max_files:
                    return found
    return found


def build_reverse_graph(root: Path) -> tuple[set[str], dict[str, set[str]]]:
    files = collect_source_files(root)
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

    rev_adj: dict[str, set[str]] = defaultdict(set)
    for f, rel in zip(files, rel_files):
        ext = f.suffix.lower()
        txt = f.read_text(encoding="utf-8", errors="ignore")
        if ext == ".py":
            try:
                tree = ast.parse(txt)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            parts = alias.name.split(".")
                            for i in range(len(parts), 0, -1):
                                cand = ".".join(parts[:i])
                                if cand in py_idx and py_idx[cand] != rel:
                                    rev_adj[py_idx[cand]].add(rel)
                                    break
                    elif isinstance(node, ast.ImportFrom):
                        if node.level > 0:
                            anchor = f.parent
                            for _ in range(node.level - 1):
                                anchor = anchor.parent
                            target = anchor / node.module.replace(".", "/") if node.module else anchor
                            for p in (Path(str(target) + ".py"), target / "__init__.py"):
                                try:
                                    dep = p.resolve().relative_to(root).as_posix()
                                    if dep in rel_set and dep != rel:
                                        rev_adj[dep].add(rel)
                                except ValueError:
                                    pass
                        elif node.module:
                            cands = [node.module] + [f"{node.module}.{a.name}" for a in node.names]
                            for c in cands:
                                parts = c.split(".")
                                for i in range(len(parts), 0, -1):
                                    pref = ".".join(parts[:i])
                                    if pref in py_idx and py_idx[pref] != rel:
                                        rev_adj[py_idx[pref]].add(rel)
                                        break
            except SyntaxError:
                pass
        elif ext in JS_EXTS:
            for m in JS_IMPORT_RE.finditer(txt):
                spec = m.group(1) or m.group(2)
                if not spec:
                    continue
                bases: list[Path] = []
                if spec.startswith("."):
                    bases.append((f.parent / spec).resolve())
                elif spec.startswith("@/"):
                    bases.extend([(root / "src" / spec[2:]).resolve(), (root / spec[2:]).resolve()])
                for base in bases:
                    probes = [base] + [Path(str(base) + e) for e in JS_EXTS] + [base / f"index{e}" for e in JS_EXTS]
                    for p in probes:
                        try:
                            dep = p.relative_to(root).as_posix()
                            if dep in rel_set and dep != rel:
                                rev_adj[dep].add(rel)
                                break
                        except ValueError:
                            continue
    return rel_set, rev_adj


def run_git_diff(root: Path, base_ref: str | None) -> tuple[list[str], str]:
    cmds = []
    if base_ref:
        cmds.append((["git", "diff", "--name-only", base_ref], ["git", "diff", "-U0", base_ref]))
    else:
        cmds.append((["git", "diff", "--name-only", "HEAD"], ["git", "diff", "-U0", "HEAD"]))
        cmds.append((["git", "diff", "--name-only", "HEAD~1..HEAD"], ["git", "diff", "-U0", "HEAD~1..HEAD"]))

    for name_cmd, patch_cmd in cmds:
        try:
            p_names = subprocess.run(name_cmd, cwd=str(root), capture_output=True, text=True, timeout=8, check=False)
            if p_names.returncode == 0 and p_names.stdout.strip():
                files = [ln.strip() for ln in p_names.stdout.splitlines() if ln.strip()]
                p_patch = subprocess.run(patch_cmd, cwd=str(root), capture_output=True, text=True, timeout=8, check=False)
                return files, p_patch.stdout
        except Exception:
            continue
    return [], ""


def inspect_patch_red_flags(patch_text: str) -> tuple[list[dict[str, Any]], list[dict[str, str]], int, int]:
    red_flags: list[dict[str, Any]] = []
    added_deps: list[dict[str, str]] = []
    added_lines = 0
    deleted_lines = 0
    current_file = ""

    for line in patch_text.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:].strip()
            continue
        if line.startswith("---") or line.startswith("@@"):
            continue
        if line.startswith("+"):
            added_lines += 1
            body = line[1:]
            if not is_test_file(current_file):
                for label, rx in SECRET_PATTERNS:
                    if rx.search(body):
                        red_flags.append({"severity": "CRITICAL", "type": label, "file": current_file})
                if DESTRUCTIVE_SQL_RE.search(body):
                    red_flags.append({"severity": "HIGH", "type": "Destructive SQL migration", "file": current_file})

            manifest_name = Path(current_file).name
            if manifest_name in DEP_MANIFESTS:
                pkg_match = re.search(r'"([@a-zA-Z0-9._/-]+)"\s*:\s*"[\^~>=<0-9a-zA-Z.*-]+"', body)
                if pkg_match and pkg_match.group(1) not in ("name", "version", "private", "type", "main", "license"):
                    added_deps.append({"manifest": current_file, "package": pkg_match.group(1)})
                elif manifest_name == "requirements.txt":
                    req_m = re.match(r"^\s*([A-Za-z0-9_.-]+)\s*(?:[=<>!~].*)?$", body)
                    if req_m and not body.strip().startswith("#"):
                        added_deps.append({"manifest": current_file, "package": req_m.group(1)})
        elif line.startswith("-"):
            deleted_lines += 1

    return red_flags, added_deps, added_lines, deleted_lines


def analyze_blast_radius(
    root: Path,
    base_ref: str | None = None,
    explicit_files: list[str] | None = None,
) -> dict[str, Any]:
    root = root.resolve()
    rel_set, rev_adj = build_reverse_graph(root)

    if explicit_files:
        changed_files = [f.strip() for f in explicit_files if f.strip()]
        patch_text = ""
    else:
        changed_files, patch_text = run_git_diff(root, base_ref)

    red_flags, added_deps, added_lines, deleted_lines = inspect_patch_red_flags(patch_text)

    direct_dependents: set[str] = set()
    transitive_dependents: set[str] = set()
    impacted_tests: set[str] = set()
    untested_source_changes: list[str] = []

    changed_set = set(changed_files)
    hop_map: dict[str, int] = {c: 0 for c in changed_files}
    queue: deque[tuple[str, int]] = deque((c, 0) for c in changed_files)

    per_file_coverage: dict[str, bool] = {c: is_test_file(c) for c in changed_files}

    while queue:
        cur, dist = queue.popleft()
        for dep in rev_adj.get(cur, set()):
            if dep not in hop_map:
                hop_map[dep] = dist + 1
                queue.append((dep, dist + 1))
                if dist + 1 == 1:
                    direct_dependents.add(dep)
                else:
                    transitive_dependents.add(dep)
            if is_test_file(dep):
                impacted_tests.add(dep)

    for c in changed_files:
        if c in rel_set and not is_test_file(c):
            seen = {c}
            q = deque([c])
            covered = False
            while q:
                u = q.popleft()
                for nxt in rev_adj.get(u, set()):
                    if is_test_file(nxt):
                        covered = True
                        break
                    if nxt not in seen:
                        seen.add(nxt)
                        q.append(nxt)
                if covered:
                    break
            per_file_coverage[c] = covered
            if not covered:
                untested_source_changes.append(c)

    raw_score = (
        len(changed_files) * 4
        + len(direct_dependents) * 7
        + len(transitive_dependents) * 3
        + len(untested_source_changes) * 8
        + len(added_deps) * 6
        + sum(35 if rf["severity"] == "CRITICAL" else 18 for rf in red_flags)
        + min(20, (added_lines + deleted_lines) // 60)
    )
    risk_score = min(100, raw_score)
    if risk_score >= 75 or any(rf["severity"] == "CRITICAL" for rf in red_flags):
        risk_level = "CRITICAL"
    elif risk_score >= 50:
        risk_level = "HIGH"
    elif risk_score >= 25:
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"

    return {
        "repository": root.name,
        "baseRef": base_ref or "HEAD",
        "riskScore": risk_score,
        "riskLevel": risk_level,
        "diffStats": {
            "changedFilesCount": len(changed_files),
            "addedLines": added_lines,
            "deletedLines": deleted_lines,
            "directDependentsCount": len(direct_dependents),
            "transitiveDependentsCount": len(transitive_dependents),
            "impactedTestsCount": len(impacted_tests),
            "untestedChangedFilesCount": len(untested_source_changes),
        },
        "changedFiles": sorted(changed_files),
        "directDependents": sorted(direct_dependents - changed_set),
        "transitiveDependents": sorted(transitive_dependents - changed_set),
        "impactedTests": sorted(impacted_tests),
        "untestedSourceChanges": sorted(untested_source_changes),
        "newDependenciesToVerify": added_deps,
        "redFlags": red_flags,
    }


def render_blast_html(data: dict[str, Any]) -> str:
    level_colors = {
        "LOW": "#34d399",
        "MEDIUM": "#fbbf24",
        "HIGH": "#fb923c",
        "CRITICAL": "#fb7185",
    }
    col = level_colors.get(data["riskLevel"], "#38bdf8")
    payload = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Blast Radius — {data["repository"]}</title>
<style>
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Inter", sans-serif;
    background: #0b1020; color: #f1f5f9; margin: 0; padding: 20px;
  }}
  .wrap {{ max-width: 960px; margin: 0 auto; display: grid; gap: 16px; }}
  .hero {{
    display: flex; align-items: center; justify-content: space-between; gap: 20px;
    background: #11182b; border: 1px solid rgba(148,163,184,0.18);
    border-radius: 14px; padding: 18px 22px; flex-wrap: wrap;
  }}
  .gauge {{
    display: flex; align-items: center; gap: 16px;
  }}
  .ring {{
    width: 74px; height: 74px; border-radius: 50%;
    border: 5px solid {col}; display: grid; place-items: center;
    font-size: 22px; font-weight: 800; color: {col};
    box-shadow: 0 0 22px {col}33;
  }}
  .badge {{
    display: inline-block; padding: 3px 10px; border-radius: 999px;
    background: {col}22; color: {col}; font-weight: 700; font-size: 12px;
  }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 12px; }}
  .card {{
    background: #11182b; border: 1px solid rgba(148,163,184,0.16);
    border-radius: 12px; padding: 14px;
  }}
  .card h3 {{ margin: 0 0 8px; font-size: 12px; text-transform: uppercase; color: #94a3b8; }}
  .big {{ font-size: 24px; font-weight: 700; }}
  .list {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }}
  .chip {{
    font-size: 11.5px; padding: 4px 8px; border-radius: 6px;
    background: rgba(56,189,248,0.1); border: 1px solid rgba(56,189,248,0.25);
  }}
  .chip.warn {{ background: rgba(251,113,133,0.12); border-color: rgba(251,113,133,0.4); color: #fda4af; }}
  a.pro {{
    color: #93c5fd; font-size: 12px; text-decoration: none;
    border: 1px solid rgba(147,197,253,0.35); padding: 6px 12px; border-radius: 999px;
  }}
</style>
</head>
<body>
<div class="wrap" id="app"></div>
<script>
const D = {payload};
const chips = (arr, cls="") => arr.length
  ? arr.map(x => `<span class="chip ${{cls}}">${{typeof x === 'string' ? x : (x.type + ': ' + x.file)}}</span>`).join("")
  : `<span style="color:#64748b;font-size:12px">None</span>`;

document.getElementById("app").innerHTML = `
  <div class="hero">
    <div class="gauge">
      <div class="ring">${{D.riskScore}}</div>
      <div>
        <div class="badge">${{D.riskLevel}} BLAST RADIUS</div>
        <h2 style="margin:6px 0 2px;font-size:18px">Code Atlas · PR Impact Report (${{D.repository}})</h2>
        <div style="color:#94a3b8;font-size:12.5px">Base: ${{D.baseRef}} · +${{D.diffStats.addedLines}} / -${{D.diffStats.deletedLines}} lines</div>
      </div>
    </div>
    <a class="pro" href="https://github.com/gurodino/code-atlas/blob/main/COMMERCIAL.md" target="_blank">Automate on GitHub PRs →</a>
  </div>
  <div class="grid">
    <div class="card"><h3>Changed Files (0-Hop)</h3><div class="big">${{D.diffStats.changedFilesCount}}</div><div class="list">${{chips(D.changedFiles)}}</div></div>
    <div class="card"><h3>Direct Dependents (1-Hop)</h3><div class="big">${{D.diffStats.directDependentsCount}}</div><div class="list">${{chips(D.directDependents)}}</div></div>
    <div class="card"><h3>Transitive Impact (2+ Hops)</h3><div class="big">${{D.diffStats.transitiveDependentsCount}}</div><div class="list">${{chips(D.transitiveDependents)}}</div></div>
    <div class="card"><h3>Impacted Test Suites</h3><div class="big">${{D.diffStats.impactedTestsCount}}</div><div class="list">${{chips(D.impactedTests)}}</div></div>
  </div>
  <div class="grid">
    <div class="card"><h3>Untested Source Changes</h3><div class="list">${{chips(D.untestedSourceChanges, "warn")}}</div></div>
    <div class="card"><h3>Security & Migration Red Flags</h3><div class="list">${{chips(D.redFlags, "warn")}}</div></div>
    <div class="card"><h3>New Packages (Verify Registry)</h3><div class="list">${{chips(D.newDependenciesToVerify.map(d => d.package + " (" + d.manifest + ")"), "warn")}}</div></div>
  </div>
`;
</script>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Code Atlas: Analyze PR / git diff blast radius and pre-merge risk.")
    parser.add_argument("target", nargs="?", default=".", help="Path to git repository")
    parser.add_argument("--base", default=None, help="Git base ref (e.g., origin/main, HEAD~1)")
    parser.add_argument("--files", default=None, help="Comma-separated relative file paths (overrides git diff)")
    parser.add_argument("--html", metavar="FILE", help="Write standalone Blast-Radius HTML widget to FILE")
    parser.add_argument("--json", action="store_true", help="Print JSON report to stdout")
    args = parser.parse_args()

    explicit = [x for x in args.files.split(",")] if args.files else None
    report = analyze_blast_radius(Path(args.target), base_ref=args.base, explicit_files=explicit)

    if args.html:
        out = Path(args.html).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render_blast_html(report), encoding="utf-8")
        report["htmlArtifact"] = str(out)

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
