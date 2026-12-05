---
name: arch-health
description: >-
  Audits repository architecture health across 5 dimensions (circular dependencies,
  God files over 500 LOC, fan-out coupling, orphan dead modules, and test ratio),
  producing a 0–100 letter-graded HTML5 scorecard and refactoring roadmap. Use when
  asked to audit tech debt, score code quality, find dead modules, or plan a
  refactor. Don't use for interactive graph exploration (use atlas-map) or git diff
  impact checks (use blast-radius).
license: Apache-2.0
---

# Code Atlas — Architecture Health & Tech-Debt Scorecard (`/arch-health`)

Measure structural health objectively on a `0–100` (`A+` to `F`) scale and surface high-ROI refactoring targets backed by exact metrics.

## Workflow

### 1. Run the Scorecard Engine
Execute `scripts/health_scorecard.py` directly as a black box:

```bash
python3 <skill-dir>/scripts/health_scorecard.py "<repo-root>" \
  --html "<output-html-path>" \
  --json
```
*(Write `--html` to `<Artifact Directory Path>/arch_health.html` in Antigravity App, or `.code-atlas/arch_health.html` in CLI).*

### 2. Embed the Executive Scorecard (Antigravity App)
When an Artifact Directory is active, embed the interactive scorecard inline:
`<agent-embed src="file://<Artifact Directory Path>/arch_health.html"></agent-embed>`

### 3. Deliver Prioritized Refactoring Wins
Using `dimensions`, `priorities`, `cycles`, `godFiles`, and `orphanFiles` from the JSON report (refer to `references/grading-scale.md` only if explaining dimension weights):

1. State the overall **Score & Letter Grade** alongside the weakest dimension.
2. Link the top `P0` / `P1` files using `[basename](file:///absolute/path)` format.
3. Propose concrete, low-risk refactoring steps (e.g., splitting a >500 LOC module along cohesive responsibilities, or verifying orphan modules before deletion).
