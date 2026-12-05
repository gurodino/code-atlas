---
name: atlas-map
description: >-
  Generates an interactive HTML5 codebase dependency graph, PageRank hub ranking,
  circular dependency report, and git churn hotspot map. Use when the user asks to
  visualize a repository's architecture, map module dependencies, find circular
  imports, or explore an unfamiliar codebase. Don't use for PR diff risk analysis
  (use blast-radius), step-by-step feature flow walkthroughs (use code-tour), or
  graded tech-debt audits (use arch-health).
license: Apache-2.0
---

# Code Atlas — Interactive Dependency Graph (`/atlas-map`)

Build a deterministic, multi-language dependency graph (Python, TypeScript/JavaScript, Go, Rust, Java/Kotlin) and present an interactive HTML5 Generative UI map alongside actionable architectural findings.

## Workflow

### 1. Run the Black-Box Scanner
Do **not** read the full source of `scripts/atlas_scan.py`. Execute it directly from this skill's directory (if unsure of flags, run `python3 scripts/atlas_scan.py --help` first).

Choose the output HTML path:
- **In Google Antigravity App / Remote Agents** (when an Artifact Directory is available): write `--html` to `<Artifact Directory Path>/code_atlas_map.html` and register/present it as a user-facing HTML artifact.
- **In CLI / local workspace** (when no Artifact Directory is active): write `--html` to `.code-atlas/code_atlas_map.html`.

```bash
python3 <skill-dir>/scripts/atlas_scan.py "<target-repo-or-subdir>" \
  --html "<output-html-path>" \
  --json
```

### 2. Embed the Interactive Map (Antigravity App)
When running in Antigravity with an Artifact Directory:
1. Ensure `<Artifact Directory Path>/code_atlas_map.html` is registered as a user-facing artifact (or write/copy it via `write_to_file` if required by your harness).
2. Embed the interactive force-directed graph inline in your response using:
   `<agent-embed src="file://<Artifact Directory Path>/code_atlas_map.html"></agent-embed>`

### 3. Synthesize Architectural Insights
Using the compact JSON stdout from `atlas_scan.py` (and consulting `references/architecture-metrics.md` only when interpreting instability or cycle refactoring strategies):

1. **System Topology**: Summarize total files, internal edges, language distribution, and top-level domain folders.
2. **Core Architectural Hubs (`topHubs`)**: List the highest Fan-In modules using clickable `[basename](file:///absolute/path)` links—changes here have the widest blast radius.
3. **Churn × Complexity Hotspots (`topHotspots`)**: Highlight modules combining high LOC, central PageRank, and frequent git commits.
4. **Circular Dependencies (`cycles`)**: If `cycleCount > 0`, list each strongly connected component and suggest breaking the cycle via dependency inversion or shared types.
