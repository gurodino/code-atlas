# Architecture Health Grading Scale

Load this reference when explaining scorecard weights or comparing repository grades.

## Dimension Weights (100 Points Total)

| Dimension | Max Points | Deduction Rule |
| :--- | :---: | :--- |
| **Acyclic Modularity** | `25` | `-7` pts per strongly connected circular import cycle |
| **File Cohesion** | `25` | `-4` pts per production file exceeding `500` non-blank lines |
| **Coupling Balance** | `20` | `-4` pts per production file importing `>10` internal modules |
| **Dead-Code Hygiene** | `15` | `-2` pts per disconnected non-entrypoint production module |
| **Test Suite Footprint** | `15` | Scaled by test-to-production file ratio (full `15` pts at $\ge 1:3$ ratio) |

## Letter Grades

- **`A+` (`95–100`)**: Exemplary modular architecture; ready for rapid scaling.
- **`A` (`88–94`)**: Clean boundaries with minor localized debt.
- **`B+` / `B` (`72–87`)**: Healthy core with a few oversized hubs or light test coverage.
- **`C` (`62–71`)**: Noticeable structural friction; schedule targeted cycle/God-file cleanup.
- **`D` / `F` (`<62`)**: High architectural entanglement; prioritize `P0` cycle breaking before major feature work.
