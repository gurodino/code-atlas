# Carousel & Mermaid Tour Templates

Load this reference when formatting an onboarding walkthrough artifact or multi-slide feature tour.

## Mermaid Sequence Diagram Rules
- Always quote participant aliases and message labels if they contain `/`, `(`, `)`, or `:`.
- Keep participant count between 3 and 6 for readability.

```mermaid
sequenceDiagram
    participant CLI as "CLI / HTTP Entry"
    participant Svc as "Domain Service"
    participant Store as "Storage / Output"
    CLI->>Svc: "Validate & dispatch input"
    Svc->>Store: "Persist / render result"
    Store-->>CLI: "Structured response"
```

## Antigravity Slide Carousel Pattern
Use four backticks (````carousel`) so fenced code snippets nest cleanly inside slides:

````markdown
````carousel
### Stop 1 of 4 · Entrypoint & Input Validation
**Location:** [main.py](file:///abs/path/to/main.py#L12-L34)

Parses CLI flags / HTTP payload and normalizes request parameters before invoking domain logic.
```python
def handle_request(payload: Request) -> Response:
    ...
```
<!-- slide -->
### Stop 2 of 4 · Core Domain Execution
**Location:** [engine.py](file:///abs/path/to/engine.py#L45-L82)

Executes the core business invariant and emits structured output.
````
````
