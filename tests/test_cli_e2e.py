# Copyright 2026 gurodino (https://github.com/gurodino/code-atlas)
# SPDX-License-Identifier: Apache-2.0
"""End-to-end CLI execution tests verifying black-box script invocation."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestCliEndToEnd(unittest.TestCase):
    def test_all_skill_scripts_run_cleanly_on_self(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            atlas_html = out_dir / "atlas.html"
            health_html = out_dir / "health.html"

            p1 = subprocess.run(
                [sys.executable, str(REPO_ROOT / "skills/atlas-map/scripts/atlas_scan.py"), str(REPO_ROOT), "--html", str(atlas_html), "--json"],
                capture_output=True,
                text=True,
                check=True,
            )
            data1 = json.loads(p1.stdout)
            self.assertGreaterEqual(data1["summary"]["totalFiles"], 6)
            self.assertTrue(atlas_html.is_file())

            p2 = subprocess.run(
                [sys.executable, str(REPO_ROOT / "skills/arch-health/scripts/health_scorecard.py"), str(REPO_ROOT), "--html", str(health_html), "--json"],
                capture_output=True,
                text=True,
                check=True,
            )
            data2 = json.loads(p2.stdout)
            self.assertGreaterEqual(data2["score"], 95)
            self.assertEqual(data2["grade"], "A+")
            self.assertTrue(health_html.is_file())

            p3 = subprocess.run(
                [sys.executable, str(REPO_ROOT / "skills/code-tour/scripts/trace_entrypoints.py"), str(REPO_ROOT)],
                capture_output=True,
                text=True,
                check=True,
            )
            data3 = json.loads(p3.stdout)
            self.assertGreaterEqual(data3["entrypointsCount"], 4)


if __name__ == "__main__":
    unittest.main()
