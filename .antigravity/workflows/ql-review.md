---
description: [Quality Loop] Asynchronous review for tech-debt, architecture formalization, and security.
---

# /ql-review

This workflow initiates a Quality Loop (QL) review. It performs a comprehensive heuristic review and formalizes "Implied ADRs" recorded during development. **It must NOT alter any code during this phase.**

## Agent Execution Steps

1. **Perform Review**
   - Read the codebase or the specified section.
   - Search for "Implied ADR" notes in `.antigravity/reports/tmp/implied-adr/implied-adr-*.md`.
   - **Goal Drift Check & Non-Goals Deviation Check**: Cross-check the implementation against the Problem Frame (`Who / Outcome / Non-Goals`) defined in `/investigate` (`.antigravity/reports/investigate-latest.md`) or `/mission`:
     - **Goal Drift Check**: Verify that the code directly serves the `Desired Outcome` for the `Target Actor (Who)` rather than drifting into unrequested features or means-over-ends complexity.
     - **Non-Goals Deviation Check**: Flag any scope creep, speculative hooks, or changes that violate the declared `Non-Goals`.
   - Apply the `review` skill (`.antigravity/skills/review/SKILL.md`) using the Adversarial Protocol: enforce Negative Quota (identify >= 2 YAGNI / over-engineering points), verify Hard Boundary contract tests, and eliminate premature abstractions.

2. **Generate Report**
   - Output the findings (including Goal Drift Check, Non-Goals deviation check, YAGNI/architecture, and security findings) as a triagable checklist in `.antigravity/reports/ql-report-latest.md`.
   - Use `[ ]` syntax so the user can select items to fix, ADRs to formalize, or return to `/investigate` if Problem Frame drift is found.
   - **STOP** and wait for human triage.
