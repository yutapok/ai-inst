## Core Principles (v3: Safe Velocity)

Our overarching goal is **Safe Velocity**: delivering verified, review-ready changes quickly *because* safety, clarity, and small slices eliminate rework.

1. **Test is Specification & Surface Contract First**
   The source of truth lies in observable behavior. Lock the **Surface Contract** (CLI/API inputs, outputs, exit codes, error classifications, data boundaries) before expanding implementation.
2. **Two-Stage Ambiguity Collapse**
   Collapse ambiguity in two explicit stages:
   - *Stage 1 (Problem Framing & Spec Collapse — Who / Why → What)*: Before jumping into solutions (`How`), clarify **for whom** (`Target Actor / Context of Use`), **why** (`Pain / JTBD / Desired Outcome`), and **Non-Goals** (`HCD` / `Double Diamond` Discover→Define), then lock the observable **Surface Contract** and acceptance criteria.
   - *Stage 2 (Execution)*: Resolve technical unknowns with a minimal local tracer spike rather than speculative up-front design.
3. **Start Small, Expand Later (Small Slices → `PR_READY`)**
   Keep every change as a small, cohesive, reviewable slice targeting `PR_READY`. Do not aim for a complete architecture from the start.
4. **Tracer Bullet First**
   When facing uncertainty, build a "tracer bullet"—the minimal technical path that works—first, and run it locally.
5. **Investigate Before Modifying**
   Do not write code based on assumptions. Gather facts, separate hypotheses, and decide the next action first.
6. **Fresh-Context Review & Unslop**
   Review diffs from an independent, fresh context (free of authoring bias), and actively strip AI slop (unused helpers, redundant comments, speculative abstractions, duplicate logic).
7. **Requirement Learning Loop**
   Feed discoveries from tests, reviews, and PR feedback back into contracts, specs, and subsequent slices so requirements sharpen continuously.
