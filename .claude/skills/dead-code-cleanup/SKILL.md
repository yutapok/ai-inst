---
name: Dead Code Cleanup
description: Remove dead code and AI slop (Unslop) after implementation has settled, including unused code, duplicate logic, pointless indirection, and redundant bloat.
---

# Dead Code Cleanup & Unslop

Use this skill after implementation has grown and you need to reduce the codebase and eliminate AI-generated bloat (**Unslop**) without changing the intended behavior.

This skill is narrower than broad `review`. Its job is to identify code, comments, and scaffolding that can be deleted, merged, inlined, or simplified after the fact.

## When to Use It

Prefer this skill when one or more of the following are true:

- A feature or refactor left behind compatibility code, temporary helpers, or tracer-era scaffolding
- Fast AI iteration introduced **AI Slop** (defensive boilerplate, narrating comments, speculative abstractions)
- The same logic appears in multiple places
- A module, function, flag, or wrapper no longer appears to be used
- The code works, but some abstraction now adds noise instead of value
- The user explicitly asks what can be safely removed

## What to Look For

### 1. Unslop (AI Slop Elimination)
- **Over-defensive boilerplate**: Redundant `try/except`, null/None checks, or fallback branches that swallow errors or duplicate guarantees already enforced by callers or types
- **Speculative abstractions**: Single-use interfaces, generic helper wrappers, unused configuration flags/options, or premature factory patterns
- **Low-signal comments & doc bloat**: Narrating comments that restate obvious code ("increment counter"), stale TODOs, or auto-generated docstrings that drift from actual behavior
- **Cargo-cult extras**: Unrequested helper files, duplicate test fixtures, or verbose logging wrappers that add no diagnostic value

### 2. Classic Dead Code & Redundancy
- **Unused code**: Unreachable functions, dead branches, stale helpers, obsolete configs, unused exports
- **Duplicate code**: Repeated transformations, mirrored validation, copy-pasted branching, overlapping helpers
- **Pointless indirection**: Wrappers that no longer hide meaningful complexity, pass-through adapters, one-use abstractions
- **Temporary leftovers**: Compatibility shims, migration glue, debug-only code, tracer hardcoding that has already been replaced
- **Redundant structure**: Nested conditionals, duplicated conversions, needless state plumbing, extra files whose only job is forwarding

## Decision Rules

For each candidate, classify it as one of:

- `DELETE`: remove it completely
- `MERGE`: collapse duplicated logic into one place
- `INLINE`: remove the extra layer and keep the behavior inline
- `SIMPLIFY`: keep the behavior but rewrite it in a smaller form
- `KEEP`: do not change it yet

Also assign one safety level:

- `Safe`: removal is strongly supported by local evidence
- `Needs Verification`: likely removable, but requires contract, test, or build confirmation
- `Needs Human Decision`: intent or compatibility risk is still unclear

## Required Evidence

Before recommending removal, gather concrete evidence:

- Search for references and call sites
- Check whether the code participates in public CLI or API Surface Contracts
- Check whether tests rely on the code directly or indirectly
- Distinguish actual dead code / AI slop from extension points, instrumentation hooks, or compatibility layers

Do not label something unused just because it is referenced infrequently.

## Hard Stops

Do not recommend autonomous deletion when:

- The code is part of a public Surface Contract and removal would change observable behavior
- The code may be a dormant feature flag or deliberate extension point with unclear ownership
- The code looks redundant but is required for **security** (input validation, auth/fail-closed checks), observability, or operations
- The code crosses an architectural boundary in a way that may require `ARCHITECTURE`

In those cases, classify it as `KEEP` or `Needs Human Decision`.

## Output Format

Report findings first. If nothing is worth removing, say so explicitly.

For each finding, include:

- `Classification`: `DELETE`, `MERGE`, `INLINE`, `SIMPLIFY`, or `KEEP`
- `Safety`: `Safe`, `Needs Verification`, or `Needs Human Decision`
- `Category`: `Unslop` or `Dead Code`
- `Why removable`: the concrete evidence
- `Suggested action`: the cleanup move
- `Verify`: the smallest check that confirms behavior still holds

Use this skill to reduce code volume and noise, not to redesign the whole system.
