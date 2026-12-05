# Copyright 2026 gurodino (https://github.com/gurodino/code-atlas)
# SPDX-License-Identifier: Apache-2.0
"""Unit tests for Code Atlas analyzers and strict Antigravity Plugin Spec compliance."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def load_module(name: str, rel_path: str):
    path = REPO_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


atlas_scan = load_module("atlas_scan", "skills/atlas-map/scripts/atlas_scan.py")
blast_analyzer = load_module("blast_analyzer", "skills/blast-radius/scripts/blast_analyzer.py")
trace_entrypoints = load_module("trace_entrypoints", "skills/code-tour/scripts/trace_entrypoints.py")
health_scorecard = load_module("health_scorecard", "skills/arch-health/scripts/health_scorecard.py")


class TestAntigravityPluginCompliance(unittest.TestCase):
    """Validates strict compliance with https://antigravity.google/schemas/v1/plugin.json and Skill bounds."""

    ALLOWED_MANIFEST_KEYS = {
        "$schema", "name", "displayName", "description", "version", "disabled",
        "logo", "suggestedPrompts", "skills", "author", "homepage",
        "repository", "license", "keywords", "extensions",
    }

    def test_plugin_manifest_schema_and_branding(self) -> None:
        manifest_path = REPO_ROOT / "plugin.json"
        self.assertTrue(manifest_path.is_file(), "plugin.json must exist at repository root")
        data = json.loads(manifest_path.read_text(encoding="utf-8"))

        unknown = set(data.keys()) - self.ALLOWED_MANIFEST_KEYS
        self.assertEqual(unknown, set(), f"Unsupported keys in plugin.json: {unknown}")
        self.assertEqual(data["$schema"], "https://antigravity.google/schemas/v1/plugin.json")
        self.assertRegex(data["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")

        for forbidden_prefix in ("antigravity", "gemini", "claude", "cursor"):
            self.assertFalse(data["name"].startswith(forbidden_prefix))
            self.assertFalse(data["displayName"].lower().startswith(forbidden_prefix))
        self.assertFalse(data["displayName"].lower().endswith("plugin"))

        self.assertLessEqual(len(data.get("suggestedPrompts", [])), 3)
        logo_path = REPO_ROOT / data["logo"]
        self.assertTrue(logo_path.is_file(), "Bundled logo must exist")

    def test_skills_structure_budgets_and_permissions(self) -> None:
        skills_dir = REPO_ROOT / "skills"
        skill_folders = sorted(p for p in skills_dir.iterdir() if p.is_dir())
        self.assertEqual(len(skill_folders), 4)

        total_description_chars = 0
        for folder in skill_folders:
            skill_md = folder / "SKILL.md"
            self.assertTrue(skill_md.is_file(), f"Missing SKILL.md in {folder.name}")
            raw = skill_md.read_text(encoding="utf-8")
            self.assertLess(len(raw.encode("utf-8")), 24_000, f"{folder.name}/SKILL.md exceeds 24KB preload limit")
            self.assertLess(len(raw.splitlines()), 500, f"{folder.name}/SKILL.md exceeds 500 lines")

            self.assertTrue(raw.startswith("---\n"), f"{folder.name}/SKILL.md missing YAML frontmatter")
            fm = raw.split("---\n", 2)[1]
            name_m = re.search(r"^name:\s*(\S+)", fm, re.MULTILINE)
            self.assertIsNotNone(name_m)
            self.assertEqual(name_m.group(1), folder.name, "Skill name must match directory name")
            self.assertIn("Don't use", fm, f"{folder.name} description should include negative triggers")
            total_description_chars += len(fm)

            for script in (folder / "scripts").glob("*.py"):
                mode = script.stat().st_mode
                self.assertTrue(bool(mode & stat.S_IXUSR), f"{script} must be executable (0755)")

        # Estimate tokens (~4 chars/token) well below Antigravity's 20,000-token customization budget
        estimated_tokens = total_description_chars // 4
        self.assertLess(estimated_tokens, 1500)

    def test_custom_subagent_manifest(self) -> None:
        scout = REPO_ROOT / "agents" / "atlas-scout.md"
        self.assertTrue(scout.is_file())
        txt = scout.read_text(encoding="utf-8")
        self.assertIn("name: atlas-scout", txt)
        self.assertIn("subagent: true", txt)


class TestCodeAtlasAnalyzers(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

        # Create multi-language sample project with an intentional cycle (a.py <-> b.py)
        (self.root / "core").mkdir()
        (self.root / "web").mkdir()
        (self.root / "tests").mkdir()

        (self.root / "core" / "a.py").write_text(
            "from core import b\n\ndef alpha():\n    return b.beta()\n",
            encoding="utf-8",
        )
        (self.root / "core" / "b.py").write_text(
            "from core import a\n\ndef beta():\n    return 42\n",
            encoding="utf-8",
        )
        (self.root / "app.py").write_text(
            'from core import a\n\n@router.get("/health")\ndef health():\n    return a.alpha()\n\nif __name__ == "__main__":\n    health()\n',
            encoding="utf-8",
        )
        (self.root / "web" / "util.ts").write_text(
            "export function formatId(x: string) { return x.trim(); }\n",
            encoding="utf-8",
        )
        (self.root / "web" / "client.ts").write_text(
            'import { formatId } from "./util";\nexport const run = () => formatId("ok");\n',
            encoding="utf-8",
        )
        (self.root / "tests" / "test_app.py").write_text(
            "import app\n\ndef test_smoke():\n    assert app.health() == 42\n",
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_atlas_scan_graph_cycles_and_html(self) -> None:
        report = atlas_scan.analyze_repository(self.root)
        self.assertEqual(report["summary"]["totalFiles"], 6)
        self.assertEqual(report["summary"]["cycleCount"], 1)
        self.assertEqual(sorted(report["cycles"][0]), ["core/a.py", "core/b.py"])

        html = atlas_scan.render_html(report)
        self.assertIn("<canvas id=\"graphCanvas\">", html)
        self.assertIn("core/a.py", html)

    def test_blast_radius_reverse_bfs_and_secret_scan(self) -> None:
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=self.root, check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=self.root, check=True)
        subprocess.run(["git", "add", "."], cwd=self.root, check=True)
        subprocess.run(["git", "commit", "-qm", "init"], cwd=self.root, check=True)

        # Modify core/b.py -> should impact core/a.py (1-hop), app.py (2-hop), tests/test_app.py (3-hop)
        (self.root / "core" / "b.py").write_text(
            'from core import a\nAWS_KEY = "AKIA1234567890ABCDEF"\ndef beta():\n    return 99\n',
            encoding="utf-8",
        )
        res = blast_analyzer.analyze_blast_radius(self.root)
        self.assertIn("core/b.py", res["changedFiles"])
        self.assertIn("core/a.py", res["directDependents"])
        self.assertIn("app.py", res["transitiveDependents"])
        self.assertIn("tests/test_app.py", res["impactedTests"])
        self.assertEqual(res["riskLevel"], "CRITICAL")
        self.assertTrue(any(rf["type"] == "AWS Access Key" for rf in res["redFlags"]))

    def test_trace_entrypoints(self) -> None:
        tour = trace_entrypoints.discover_entrypoints(self.root, query="health")
        self.assertGreaterEqual(tour["entrypointsCount"], 2)
        labels = [e["label"] for e in tour["entrypoints"]]
        self.assertIn("GET /health", labels)
        self.assertTrue(len(tour["tracedFlows"]) >= 1)

    def test_health_scorecard(self) -> None:
        card = health_scorecard.evaluate_health(self.root)
        self.assertEqual(card["counts"]["cycles"], 1)
        self.assertTrue(0 <= card["score"] <= 100)
        html = health_scorecard.render_health_html(card)
        self.assertIn("Architecture Health Score", html)


if __name__ == "__main__":
    unittest.main()
