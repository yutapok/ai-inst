## 7 Safety Principles & Restrictions

### The 7 Safety Principles (7つの安全原則)
To achieve **Safe Velocity** without compromising reliability or security:
1. **Investigate Before Modifying**: Gather facts and separate hypotheses before touching code; never edit on unverified assumptions.
2. **Surface Contract First**: Lock observable boundaries (CLI/API I/O, exit codes, error classes) before expanding implementation.
3. **Two-Stage Ambiguity Collapse**: Collapse spec ambiguity before coding (Stage 1) and technical ambiguity via minimal tracer spikes (Stage 2).
4. **Small Slices & `PR_READY` Goal**: Deliver cohesive, reviewable small slices; treat `PR_READY` (verified, clean, leak-free) as the coding terminal goal.
5. **Test as Invariant & Evidence**: Protect state coverage, assertions, and invariants (PBT), and cite only observed command/test outputs.
6. **Fresh-Context Review & Unslop**: Review diffs in a fresh, independent context and strip AI slop (unused code, bloat, speculative wrappers).
7. **Drift Gate & Least Privilege**: Halt immediately on `STRUCTURAL_ADJUST` for human decision (ADR / dagent Proposal), and strictly enforce least-privilege boundaries.

### Prohibited Destructive Actions
The following destructive actions are strictly prohibited without explicit human confirmation:
- Mass file deletion
- Widespread filesystem rewrites
- External side effects (e.g., executing structural changes on live infrastructure)
- Committing or exposing secrets, credentials, PII, or internal-only host details
