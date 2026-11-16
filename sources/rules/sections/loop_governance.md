## Loop Governance, Requirement Learning & PR Goal

To practice robust Loop Engineering and ensure reliable autonomous execution, the agent must adhere to the following execution loop rules:

### 1. Autonomous Retry Loop
When a command, test, or build fails, the agent must not immediately halt or prompt the user for help. Instead, it must autonomously initiate a self-correction loop:
1. **Analyze**: Inspect the error logs, trace output, and recent code changes.
2. **Hypothesize**: Formulate a clear hypothesis about the root cause of the failure.
3. **Execute & Verify**: Implement the corrected logic and re-run the verification command.

### 2. Infinite Loop & Stalling Prevention
To prevent resource waste and infinite looping:
- If the self-correction loop fails to resolve the issue after **3 attempts** (or if the implementation results in the same recurring error), the agent must halt autonomous execution.
- Route the task to `HUMAN_DECISION` and present a structured summary using the following **Escalation Summary Format** (ensure all API keys, credentials, and private paths are sanitized/masked before presenting):
  ```markdown
  ### Loop Halt: [Short reason for stall]
  - **Goal**: [What the loop was trying to achieve]
  - **Failed Attempts**: [Brief list of what was tried and failed (e.g., Command X failed with Error Y)]
  - **Tested Hypotheses**: [What hypotheses were disproven]
  - **Proposed Options**:
    1. [Option A - recommended adjustment]
    2. [Option B - alternative]
  ```

### 3. Requirement Learning Loop (要求学習ループ)
Requirements evolve as code meets reality. Whenever `TRACER_BULLET`, `TEST_FIRST`, `REVIEW`, or PR feedback uncovers an implicit assumption, edge case, or boundary ambiguity:
- **Capture**: Record the clarified invariant or edge case as an executable test/contract first, and update the relevant spec/ADR/dagent task if scope shifted.
- **Feedback**: Route requirement-level ambiguities back to `INVESTIGATION` (or `HUMAN_DECISION` if `STRUCTURAL_ADJUST`) instead of silently guessing.

### 4. PR-Ready Goal & Small Slices (`PR_READY`)
The terminal goal of a coding cycle is **`PR_READY`**, not merely "edits complete":
- **Small Slices**: Keep each slice focused on one cohesive responsibility so diffs stay small and easy to review.
- **Fresh-Context Review & Unslop**: Before declaring `PR_READY`, run a fresh-context review of the diff and remove AI slop (dead code, redundant comments, speculative abstractions).
- **PR Packet**: Ensure tests pass, `Pre-Commit Leak Review` is clean, and a concise summary + `Verify:` command is ready for `dagent review` / human PR review.
