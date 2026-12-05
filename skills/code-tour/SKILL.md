---
name: code-tour
description: >-
  Generates an interactive step-by-step codebase onboarding walkthrough using
  Antigravity slide carousels, Mermaid sequence diagrams, and line-linked file
  stops. Use when the user asks "how does X work", requests an onboarding guide,
  or wants to trace an API request or CLI command end-to-end. Don't use for full
  dependency graph visualization (use atlas-map) or PR impact scoring (use blast-radius).
license: Apache-2.0
---

# Code Atlas — Interactive Code Tour & Flow Walkthrough (`/code-tour`)

Turn unfamiliar repositories or specific features into a guided, multi-stop tour combining a **Mermaid sequence diagram** and an **Antigravity Carousel** with exact `file://` line links.

## Workflow

### 1. Discover Entrypoints & Trace the Flow
Run `scripts/trace_entrypoints.py` as a black box (pass `--query "<keyword>"` when tracing a specific feature, route, or command):

```bash
python3 <skill-dir>/scripts/trace_entrypoints.py "<repo-root>" --query "<feature-or-route>"
```

### 2. Inspect Key Stops (4–7 Stops Ideal)
From `entrypoints` and `tracedFlows`, read only the relevant line ranges (15–40 lines per stop) in the seed entrypoint, core domain logic, and persistence/output layer so every stop cites verified line numbers.

### 3. Present the Tour (Artifact or Direct Response)
For substantial onboarding guides, create a Markdown artifact in `<Artifact Directory Path>/code_tour.md` (`UserFacing: true`); for focused questions, respond directly. Structure the tour using the format in `references/carousel-templates.md`:

1. **End-to-End Sequence Diagram**: A `mermaid` `sequenceDiagram` or `flowchart LR` (always quote labels containing parentheses or slashes).
2. **Step-by-Step Carousel**: A ````carousel` block separated by `<!-- slide -->` comments, where each slide explains **one architectural stop**, links `[basename](file:///abs/path#Lstart-Lend)`, and highlights the critical invariant or data transformation.
