# Blast-Radius Risk Rubric

Load this reference when `riskLevel` is `HIGH` or `CRITICAL`, or when explaining risk scores to reviewers.

## Risk Score Formula (0–100)

- **Changed files (0-hop):** `+4` pts per file
- **Direct dependents (1-hop):** `+7` pts per module importing a modified file
- **Transitive dependents (2+ hops):** `+3` pts per downstream module
- **Untested source changes:** `+8` pts per modified source file with zero reverse-reachable test files
- **Newly added external packages:** `+6` pts per dependency (requires registry verification against slopsquatting)
- **Diff volume:** `+1` pt per 60 lines changed (capped at `+20`)
- **Security / Migration Red Flags:** `+35` pts (`CRITICAL` secret pattern) or `+18` pts (`HIGH` destructive SQL)

## Severity Thresholds

| Level | Score | Recommended Action |
| :--- | :--- | :--- |
| **LOW** | `0–24` | Safe for standard review; run directly impacted unit tests. |
| **MEDIUM** | `25–49` | Verify 1-hop callers for signature/contract compatibility. |
| **HIGH** | `50–74` | Require integration test run across transitive dependents; add tests for uncovered files. |
| **CRITICAL** | `75–100` | **Hold merge.** Rotate/remove leaked credentials, split oversized PR, or stage feature behind a flag. |
