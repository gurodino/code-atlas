---
name: blast-radius
description: >-
  Calculates the downstream blast radius of uncommitted changes, branches, or pull
  requests using reverse dependency traversal, test-coverage mapping, secret leak
  checks, and new-package verification. Use before committing, opening/reviewing a
  PR, or refactoring shared modules. Don't use for full-repository visualization
  (use atlas-map) or general codebase onboarding tours (use code-tour).
license: Apache-2.0
---

# Code Atlas — PR & Refactor Blast-Radius Analyzer (`/blast-radius`)

Quantify every direct (1-hop) and transitive (2+ hop) caller impacted by a code change, surface untested modifications, and catch leaked secrets or hallucinated packages before merge.

## Workflow

### 1. Run the Blast-Radius Analyzer
Run `scripts/blast_analyzer.py` directly as a black box (pass `--base <branch>` when comparing a feature branch, or `--files a.py,b.ts` when evaluating a proposed refactor before editing):

```bash
python3 <skill-dir>/scripts/blast_analyzer.py "<repo-root>" \
  --html "<output-html-path>" \
  --json
```
*(Use `<Artifact Directory Path>/blast_radius.html` in Antigravity App, or `.code-atlas/blast_radius.html` in local CLI).*

### 2. Embed the Visual Scorecard (Antigravity App)
When an Artifact Directory is active, present the widget inline:
`<agent-embed src="file://<Artifact Directory Path>/blast_radius.html"></agent-embed>`

### 3. Verify Findings & Blockers
Review the JSON output (consult `references/risk-rubric.md` if `riskLevel` is `HIGH` or `CRITICAL`):

1. **Red Flags (`redFlags`)**: Treat any `CRITICAL` secret match or unguarded `DROP TABLE` / `TRUNCATE` migration as a merge blocker.
2. **Slopsquatting Check (`newDependenciesToVerify`)**: For every newly added package in `package.json`, `requirements.txt`, `pyproject.toml`, `go.mod`, or `Cargo.toml`, verify the exact package name exists and is legitimate rather than an AI-hallucinated name.
3. **Targeted Test Plan (`impactedTests` & `untestedSourceChanges`)**: Run `impactedTests` to prove zero regressions, and recommend unit tests for any files listed in `untestedSourceChanges`.
