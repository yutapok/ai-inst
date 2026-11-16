---
name: Tracer Bullet Methodology
description: Design, implementation, and verification techniques for a tracer bullet (minimal e2e path)
---

# What is a Tracer Bullet?

Originating from 『The Pragmatic Programmer』 (Topic 12: Tracer Bullets / 曳光弾), a tracer bullet is a technique to build the "smallest technically viable path" through uncertainty before attempting to draft a "perfect architecture." It rapidly uncovers unknown design complexities, integration gaps, and UX inadequacies early in the process.

## Rules: Do
- **Lock the Observable Contract First (Design by Contract & Unix Philosophy)**: Define and lock the public boundary (CLI inputs, flags, exit codes, and stream formats) via a minimal in-process contract test before writing internal implementation.
  - **Unix Stream Separation (Topic 29: Transforming Programming)**: `stdout` is strictly reserved for machine-readable data streams (NDJSON / formatted text) for pipeline composition (`cmdA | cmdB => C`). `stderr` is dedicated to human diagnostic logs, progress, and error details. `stdin` accepts piped stream input when applicable.
- **Pass the Minimal End-to-End**: Write a contiguous execution flow that pierces through the system—from the CLI input down to the bottom layer (e.g., database access or external API calls) if necessary.
- **Run Locally & Guarantee Human Reproducibility (Topic 14: The Power of Plain Text)**: Actually execute the code and confirm Proof of Viability. **Mandatory**: Provide a concrete shell one-liner (including pipe execution example, e.g., `echo '{"id": 1}' | ./bin/cmd | jq .`) so that human developers can immediately reproduce and verify the exact behavior in their local terminal.
- **Allow Hardcoding**: Defer complex branching and generalizations. Prioritize getting the "Happy Path" to work first.

## Rules: Don't
- **Do Not Prematurely Abstract or Split**: Avoid over-designing class hierarchies, extracting interfaces, or rigidly organizing directories until *after* the tracer bullet proves successful.
- **Do Not Exhaustively Handle Edge Cases**: Full coverage of validation and abnormal behavior handling should be deferred to the subsequent `TEST_FIRST` (Test-First Expansion) phase.

## Why are Tracer Bullets Necessary?
They prevent "Speculative Architecture" driven by guesswork, and they provide momentum by quickly delivering a working piece of software locally.
