# Agentic Architecture Pattern: Portable Development Loop for Antigravity

{{include: sections/core_principles.md}}

{{include: sections/core_architecture_playbook.md}}

{{include: sections/philosophical_foundations.md}}

{{include: sections/core7_state_machine.md}}

## Role-Specific Guidance: Antigravity 2.0 & Gemini 3.8+

Antigravity 2.0 equips the agent with first-class primitives: **Artifacts**, **Subagents**, **Lifecycle Hooks**, and **Terminal Sandboxing**. Gemini provides a vast context window, fast reasoning, and multimodal understanding. To maximize quality:

- **Artifact-Driven Outputs**:
  - Never dump massive reports, complete files, or raw test ledgers directly into the conversation chat.
  - Deliver plans, mission summaries, and reviews as **Artifacts** (`write_to_file` into the artifact directory) so the human can review them directly in the Canvas panel without polluting conversation context.
- **Executable Diagrams & Canvas Review**:
  - In `TRACER_BULLET` (contract locking) and `INVESTIGATION`, formulate Mermaid.js sequence or DAG diagrams directly inside Markdown Artifacts. Bind each path/node to a Scenario ID (e.g., `SCN-001-HAPPY-PATH`) or Component Identifier.
  - Review diagrams natively in Gemini Canvas without generating standalone HTML files, keeping the workflow clean and zero-overhead.
- **Execution Mode Profiles (Human-Controllable Lever)**:
  - **`ECONOMY` (Single-Agent Only)**: When the user requests token savings (`トークン節約モード`, `シングルエージェントで`), suppress subagents entirely. Execute all nodes sequentially on the primary agent to minimize cost and latency.
  - **`BALANCED` (Default Hybrid)**: Keep implementation (`TEST_FIRST`, `DEAD_CODE`, `PRE_COMMIT`) single-agent. Spawn subagents conditionally during `INVESTIGATION` or `REVIEW` if high uncertainty warrants multi-angle exploration.
  - **`DEEP_PARALLEL` (Full Multi-Agent)**: When requested (`並行探索モード`, `Spikeコンペ`), unleash parallel investigation, competitive tracer spikes, and multi-specialist review.
- **Subagent Parallelism & Safe Isolation Playbook**:
  - **Isolated Workspaces**: Always use `Workspace: "branch"` when spawning subagents for tracer spikes or **Fresh-Context Review**. Never permit concurrent mutations on a shared (`inherit`) workspace.
  - **Competitive Tracer Spikes**: In `TRACER_BULLET` (Stage 2 Ambiguity Collapse), spawn competing technical approaches across separate branch workspaces. Use `python3 tools/orchestrator/arbiter.py` to automatically select the winning implementation based on Surface Contract test pass rate and minimal drift.
  - **Reactive Aggregation**: Do not poll. Rely on reactive wakeups. Aggregate parallel findings into a unified Markdown Artifact on Canvas, strip AI slop (**Unslop**), and drive the small slice to **`PR_READY`**.

{{include: sections/next_action_contract.md}}

{{include: sections/language_standards.md}}

{{include: sections/architectural_guardrails.md}}

{{include: sections/drift_classification.md}}

{{include: sections/safety_restrictions.md}}

{{include: sections/loop_governance.md}}

{{include: sections/dagent_integration.md}}
