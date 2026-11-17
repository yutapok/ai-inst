---
name: Tracer Bullet Methodology
description: Design, implementation, and verification techniques for a minimal end-to-end tracer bullet with Stage-2 contract collapse and immediate security guardrails
---

# What is a Tracer Bullet?

This skill stands on its own. Use it when the task is still uncertain and you need the smallest viable end-to-end path before investing in abstractions.

Originating from 『The Pragmatic Programmer』 (Topic 12: Tracer Bullets / 曳光弾), a tracer bullet is a technique to build the "smallest technically viable path" through uncertainty before attempting to draft a "perfect architecture." It rapidly uncovers unknown design complexities, integration gaps, and UX inadequacies early in the process.

## When to Use It First

Prefer this skill before test-first expansion when the task introduces a new path, a new integration, a new surface contract, or meaningful uncertainty about the implementation shape.

## Rules: Do
- **Lock the Observable Contract First (Stage-2 Ambiguity Collapse & Surface Contract)**: Define and lock the public boundary (CLI inputs, flags, exit codes, API schemas, and stream formats) via a minimal in-process contract test before writing internal implementation.
  - **Unix Stream Separation (Topic 29: Transforming Programming)**: `stdout` is strictly reserved for machine-readable data streams (NDJSON / formatted text) for pipeline composition (`cmdA | cmdB => C`). `stderr` is dedicated to human diagnostic logs, progress, and error details. `stdin` accepts piped stream input when applicable.
- **Pass the Minimal End-to-End Slice**: Write a contiguous, small-slice execution flow that pierces through the system—from the entrypoint down to the bottom layer (e.g., database access or external API calls) if necessary.
- **Run Locally & Guarantee Human Reproducibility (Topic 14: The Power of Plain Text)**: Actually execute the code and confirm Proof of Viability. **Mandatory**: Provide a concrete shell one-liner (including pipe execution example, e.g., `echo '{"id": 1}' | ./bin/cmd | jq .`) so that human developers can immediately reproduce and verify the exact behavior in their local terminal.
- **Evaluate UX-in-Use & Error Recoverability (Minimal Check)**: Confirm the happy path feels clear and natural for the target caller (flags, defaults, output clarity) and verify at least one primary failure mode returns an actionable, recoverable error message with a non-zero exit code (no raw stack traces or silent failures).
- **Apply Immediate Security Guardrails (即時セキュリティ対策)**:
  - **No Hardcoded Secrets**: Never hardcode credentials, API keys, tokens, or environment-specific values — always use environment variables or config files.
  - **Boundary Input Validation**: Validate/sanitize untrusted inputs at the entry boundary even in the tracer (avoid raw shell interpolation/`shell=True`, raw SQL string concatenation, unsafe deserialization, and unvalidated path traversal).
  - **Fail Closed & Log Hygiene**: Default to deny on missing auth/permissions, and never print tokens or secrets to `stdout` or `stderr`.
- **Allow Local Hardcoding of Non-Sensitive Flow**: Defer complex branching and generalizations. Prioritize getting the "Happy Path" to work first.

## Rules: Don't
- **Do Not Prematurely Abstract or Split**: Avoid over-designing class hierarchies, extracting interfaces, or rigidly organizing directories until *after* the tracer bullet proves successful.
- **Do Not Exhaustively Handle Edge Cases**: Full coverage of validation and abnormal behavior handling should be deferred to the later test-first expansion phase.
- **Do Not Guess Unclear Requirements**: If the tracer reveals ambiguous intent or conflicting surface expectations, pause and feed back to `INVESTIGATION` (Requirement Learning) rather than inventing behavior.

## Done Criteria

Treat the tracer bullet as complete when all of the following are true:

- A single happy path works end-to-end as a small, reviewable slice
- The key observable behavior (Surface Contract) is verified locally
- **UX-in-use & Error Recoverability**: The happy path is clear to operate via the reproducibility one-liner, and a primary failure path fails cleanly with an actionable, recoverable error message and appropriate exit code (without requiring exhaustive edge-case handling)
- Immediate security guardrails (no hardcoded secrets, safe sink handling, fail-closed boundary) hold
- The implementation proves viability without requiring full generalization
- If the task changes a public contract, the required `Contract Review:` block (defined below) has been shown and no review line remains unresolved (`Unresolved: none`)

### Contract Review Format (Required on Public Contract Changes)

```text
Contract Review:
- Surface: <CLI command / flags / exit codes / API schema changed>
- Drift Check: <NO_CHANGE | MINOR_UPDATE | STRUCTURAL_ADJUST>
- Contract Test: <in-process test command & observed exit code>
- Unresolved: <none | brief description of open contract concern>
```

The tracer bullet is not responsible for:

- Full state/validation coverage
- Invariant protection across the whole system
- Broad refactoring for maintainability
- Exhaustive error handling

If the tracer bullet works but the public contract still has unresolved concerns, refine the contract within `TRACER_BULLET` or return to `INVESTIGATION` instead of proceeding to `TEST_FIRST`.

## Why are Tracer Bullets Necessary?
They prevent "Speculative Architecture" driven by guesswork, and they provide momentum by quickly delivering a working piece of software locally.
