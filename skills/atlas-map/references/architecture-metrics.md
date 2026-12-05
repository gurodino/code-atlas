# Architecture Metrics Reference

Load this file only when interpreting metric edge cases or recommending refactoring strategies for cycles and unstable hubs.

## Metric Definitions

| Metric | Formula / Source | Architectural Meaning |
| :--- | :--- | :--- |
| **Fan-In ($C_a$)** | Count of internal modules importing this file | High $C_a$ means foundational shared contract; breaking changes ripple widely. |
| **Fan-Out ($C_e$)** | Count of internal modules imported by this file | High $C_e$ means high coupling; harder to unit-test in isolation. |
| **Instability ($I$)** | $I = C_e / (C_a + C_e) \in [0, 1]$ | $I \to 0$: maximally stable core. $I \to 1$: volatile leaf/orchestrator. |
| **PageRank** | 25-iteration damped graph centrality ($d = 0.85$) | Distinguishes modules imported by critical hubs from modules imported only by leaves. |
| **Hotspot Score** | Weighted PageRank (40%) + $\log(\text{LOC})$ (35%) + Git Churn (25%) | Identifies files where complexity and frequent edits collide (highest defect density). |
| **Cycles (Tarjan SCC)** | Strongly Connected Components with $|V| > 1$ | Mutual import loops that break layered architecture, tree-shaking, and incremental builds. |

## Cycle-Breaking Playbook

1. **Extract Shared Types/Interfaces**: Move DTOs, schemas, or TypeScript interfaces imported by both modules into a leaf `types` or `contracts` module ($C_e = 0$).
2. **Dependency Inversion**: Have the lower-level module accept a callback, protocol, or interface instead of importing the higher-level orchestrator.
3. **Mediator / Event Bus**: Decouple peer domain services that notify each other synchronously.
