<div align="center">

<img src="assets/logo.svg" width="96" height="96" alt="Code Atlas Logo" />

# Code Atlas

**Turn any codebase or pull request into an interactive HTML5 dependency graph, blast-radius radar, onboarding carousel, and architecture scorecard.**

*Built natively for **Google Antigravity** (`<agent-embed>` Generative UI, Slide Carousels & Custom Subagents) — and 100% compatible with Claude Code, Cursor, Codex, and Gemini CLI.*

[![CI & Plugin Spec](https://github.com/gurodino/code-atlas/actions/workflows/ci.yml/badge.svg)](https://github.com/gurodino/code-atlas/actions/workflows/ci.yml)
[![Antigravity Plugin v1](https://img.shields.io/badge/Antigravity-Native_Plugin_v1-38bdf8)](https://antigravity.google/docs/plugins/)
[![Zero Dependencies](https://img.shields.io/badge/Python_3.10+-Zero_Dependencies-34d399)](https://github.com/gurodino/code-atlas)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-818cf8)](./LICENSE)
[![Sponsor](https://img.shields.io/badge/Sponsor-%E2%9D%A4-ea4aaa?logo=githubsponsors)](https://github.com/sponsors/gurodino)

[**English**](./README.md) · [**한국어 문서 (Korean)**](./README.ko.md) · [**Pro & Enterprise**](./COMMERCIAL.md) · [**Companion: Skill Forge**](https://github.com/gurodino/skill-forge)

<br />

<img src="assets/hero-preview.svg" width="100%" alt="Code Atlas Interactive Graph, Blast-Radius & Health Preview" />

</div>

---

## Why Code Atlas?

Most agent skills are static Markdown checklists copied from generic prompt libraries. **Code Atlas** pairs **deterministic, zero-dependency static analysis engines** (`Python` · `TypeScript/JavaScript` · `Go` · `Rust` · `Java/Kotlin`) with **Google Antigravity's native visual primitives**:

- **Live `<agent-embed>` HTML5 Canvas Graphs** — Pan, zoom, search symbols, inspect Fan-In/Fan-Out, and highlight Tarjan circular dependency loops right inside chat.
- **Reverse-BFS PR Blast Radius** — Know every 1-hop direct and 2+ hop transitive dependent, auto-select impacted test suites, and block leaked secrets or AI-hallucinated packages (*slopsquatting*) before merge.
- **Token-Budget Engineered** — Every `SKILL.md` uses progressive disclosure (`references/` + black-box `scripts/`), consuming **< 5% of Antigravity's 20,000-token customization budget**.

---

## 1-Command Installation

### Option A: Google Antigravity Native Plugin *(Recommended — installs all 4 skills + `atlas-scout` subagent)*

```bash
agy plugin install https://github.com/gurodino/code-atlas
```

### Option B: Universal Agent Skills CLI *(Antigravity `.agents/skills`, Claude Code, Cursor, Codex, Gemini CLI)*

```bash
npx skills add gurodino/code-atlas
```

---

## Included Skills & Subagent

| Slash Command | Purpose | Visual Deliverable |
| :--- | :--- | :--- |
| **`/atlas-map`** | Full-repo multi-language dependency graph, PageRank hubs, Tarjan circular import cycles & git churn hotspots | Interactive 60fps HTML5 Force-Directed Graph (`<agent-embed>`) |
| **`/blast-radius`** | Uncommitted diff / PR reverse-dependency impact, secret leak check, new-package verification & test selector | Interactive Blast-Radius Risk Gauge (`LOW`–`CRITICAL`) |
| **`/code-tour`** | Discovers HTTP routes & CLI entrypoints and traces end-to-end execution hops with verified `file://` line links | Mermaid Sequence Diagram + Antigravity Slide `carousel` |
| **`/arch-health`** | 5-dimension structural audit (Cycles, God files >500 LOC, Coupling, Dead/Orphan modules, Test ratio) | Letter-Graded (`A+` to `F`) Executive HTML5 Scorecard |
| **`atlas-scout`** *(Subagent)* | Read-only sandboxed reconnaissance subagent that maps large codebases without bloating main conversation context | Compact Evidence Brief (`path:Lstart-Lend`) |

---

## Quick Usage Examples

Once installed in **Google Antigravity**, click a starter chip or type:

```text
/atlas-map Visualize this repository's architecture and highlight circular dependencies
```

```text
/blast-radius Check the downstream impact and merge risk of my current branch against main
```

```text
/code-tour Trace how authentication and API routing work end-to-end
```

```text
/arch-health Score our codebase health and give me the top 3 refactoring wins
```

### Standalone CLI Usage (No AI Agent Required)

Every analyzer in `skills/*/scripts/` runs standalone with **Python 3.10+ standard library only**:

```bash
# Generate an interactive HTML5 dependency map for any local repo
python3 skills/atlas-map/scripts/atlas_scan.py /path/to/repo --html atlas.html --json

# Run PR blast-radius analysis against origin/main
python3 skills/blast-radius/scripts/blast_analyzer.py /path/to/repo --base origin/main --html blast.html

# Generate an A+ to F architecture health scorecard
python3 skills/arch-health/scripts/health_scorecard.py /path/to/repo --html health.html
```

---

## Architecture & Repository Layout

```text
code-atlas/
├── plugin.json                     # Official Antigravity v1 plugin manifest
├── agents/
│   └── atlas-scout.md              # Read-only reconnaissance custom subagent
├── skills/
│   ├── atlas-map/                  # Interactive force-directed graph & cycle detector
│   ├── blast-radius/               # Reverse-BFS diff impact & secret/package gate
│   ├── code-tour/                  # Route/entrypoint tracer & slide carousel builder
│   └── arch-health/                # 5-dimension 0–100 architecture scorecard
├── assets/                         # Light/Dark compatible SVG branding & previews
└── tests/                          # Analyzer unit tests + strict Antigravity spec validator
```

---

## Open-Core, Sponsorship & Enterprise

Code Atlas's local single-repository analyzers and skills are free and open-source under the [**Apache-2.0 License**](./LICENSE) (see [`NOTICE`](./NOTICE)).

Need **automated GitHub PR Blast-Radius bot comments**, **multi-repo microservice federation graphs**, or **OEM/commercial licensing**?
- Explore [**Code Atlas Pro, Team & Enterprise (`COMMERCIAL.md`)**](./COMMERCIAL.md)
- Support open-source development via the **❤️ Sponsor** button at the top of this repository!

---

## Star History & Contributing

If **Code Atlas** helps you navigate or review code faster, **please give this repository a ⭐️ Star** — it helps more Antigravity and agentic coding users discover native visual skills!

```bash
# Run the full test & Antigravity strict spec validation suite locally
python3 -m unittest discover -s tests -v
```
