---
name: Investigation Methodology
description: Methodology for grasping the situation, collapsing ambiguity in two stages, and organizing facts before modifications
---

# Investigation Methodology

Before modifying any code, you must strictly follow these steps to collapse ambiguity, organize facts, and prevent assumption-based changes.

## 1. Two-Stage Ambiguity Collapse

Do not jump straight to implementation (`How`) when problem framing, requirements, or technical boundaries are unclear. Collapse ambiguity in two explicit stages:

1. **Stage 1 — Problem Framing & Intent Collapse (Upstream: Who / Why → What)**:
   - **Prevent "How先行" (Double Diamond: Discover → Define before Develop)**: Even if a prompt specifies a concrete solution (`How`, e.g., "add flag X", "refactor Y", "build API Z"), pause before designing or coding to frame **who** this is for and **why** it matters.
   - **Compact Problem Frame (ISO 9241-210 / PoV + JTBD / HMW)**:
     - **Who & Context / Job (PoV + JTBD)**: `[Who（対象ユーザー/利用状況）]` は `[As-Is の痛み・Job（When ..., I want to ...）]` のため、`[Desired Outcome（誰の何がどう変われば成功か / Do Nothing との比較）]` を必要としている。
     - **HMW Reframing**: `どうすれば [Who] が [障害] なしに [Outcome] できるか？`（既存機能の活用や実装しない選択肢を含む単純な代替案を検討する）
     - **Non-Goals**: `[今回対象外とすること]`
   - **Clarification & Safe Velocity Bypass**:
     - 新規機能、公開 CLI/API 変更、または手段（`How`）先行で `Who / Why` が曖昧な場合は、推測で実装せず選択肢を提示してユーザーに確認する（Requirement Learning）。
     - **Lightweight Bypass**: 以下のいずれかに該当する場合は長文ヒアリングで止めず、「既存仕様の誰のどの体験・不変条件を守るか」を1行確認して Stage 2 へ進んでよい:
       - 明確な再現バグ修正（`KNOWN_PATH_BUGFIX`）・タイポ修正・既存契約の復旧
       - 公開契約や外部 UX を変えない**内部リファクタリング**
       - 既存仕様の検証・回帰防止のみを行う**純粋なテスト追加**
2. **Stage 2 — Technical & Blast-Radius Collapse (Downstream)**:
   - Inspect code, logs, and contracts to replace technical guesses with verified facts.
   - Scope the work into a small, reviewable slice (Safe Velocity) before starting `TRACER_BULLET` or `TEST_FIRST`.

## 2. Gather Facts
- Extract only observable "facts" such as logs, error messages, and the current implementation code.
- Review related peripheral code, public contracts, and dependencies.

## 3. Separate Hypotheses
- Formulate hypotheses ("it might be working this way") based on the gathered facts.
- **Clearly distinguish between facts and hypotheses** when recording your findings.

## 4. Identify Unknowns
- List what is still unknown (uncertainties) that must be clarified before proceeding with implementation.
- Do not proceed with implementation blindly without doing this.

## 5. Visual Modeling with Mermaid Diagrams

To reduce human cognitive load and align mental models before writing code, formulate visual diagrams using Mermaid.js:

### A. Dynamic Call / Data Flow (Sequence Diagram)
Trace runtime calls from entrypoint down through domain services to adapters:
```mermaid
sequenceDiagram
  autonumber
  actor User as Caller
  participant CLI as CLI Entrypoint
  participant Domain as Domain Service
  participant Adapter as Data/Network Adapter

  User->>CLI: Command Invocation
  CLI->>Domain: ProcessRequest()
  Domain->>Adapter: Query / Mutate State
  Adapter-->>Domain: Result
  Domain-->>CLI: Domain Model
  CLI-->>User: Structured Output / Exit Code
```

### B. Component Dependency & Blast Radius (Flowchart / DAG)
Visualize modules affected by the proposed change, enforcing unidirectional boundaries (`CLI → Domain → Adapters`):
```mermaid
graph TD
  CLI["CLI Entrypoint (cli/app.go)"] --> Domain["Domain Service (domain/service.go)"]
  Domain --> Repo["Repository Adapter (adapter/db.go)"]
  Domain --> Client["External Client (adapter/http.go)"]

  style CLI fill:#1e293b,stroke:#38bdf8,stroke-width:2px
  style Domain fill:#1e293b,stroke:#c084fc,stroke-width:2px
  style Repo fill:#1e293b,stroke:#f87171,stroke-width:2px
```

---

## 6. Evidence Binding & Fact Attribution

Map every component in the Mermaid diagram to verified source evidence:
- **Identifier**: Node or participant name (e.g., `Domain`, `Repo`).
- **Source Location**: Exact file path and line numbers (e.g., `internal/domain/service.go:L52-L98`).
- **Code Snippet**: The minimal relevant code lines establishing the fact.
- **Observed Fact**: Proven, observed behavior from static analysis or logs.
- **Hypothesis & Unknowns**: Assumptions that still require validation during the tracer phase.
- **Classification**: `FACT` (green), `HYPOTHESIS` (yellow), or `BLAST RADIUS` (red).

---

## 7. Canvas-Native Mermaid Artifact Output

At the conclusion of an investigation:
1. Deliver the findings directly as a Markdown Artifact (e.g., `investigation_<topic>.md` in `<appDataDir>/brain/<conversation-id>/` or `reports/investigation.md`).
2. Embed the validated Mermaid diagrams (`sequenceDiagram` and `graph TD`) directly into markdown code blocks. Gemini Canvas natively renders them with vector scaling, panning, and theme styling.
3. Structure the artifact so that diagram components are directly followed by their evidence sections (clickable file links, line ranges, minimal code snippets, verified facts, and hypotheses).
4. No custom HTML compilation is required, keeping the development loop lightweight, portable, and free of external browser/CDN dependencies.

---

## 8. Maintenance Heuristics

Depending on the investigation mode, apply these specific techniques:

### Impact Analysis (Impact Scoping)
- **Dependency Crawl**: Identify all modules that depend on the component being changed.
- **Blast Radius Mapping**: List indirect side effects (e.g., shared DB state, secondary events).
- **Contract Impact**: Check if the change alters CLI inputs/outputs, schemas, or public API signatures.

### Root Cause Analysis (Bug Investigation)
- **5 Whys**: Drill down into the technical cause until the systemic failure point is found.
- **Fact Correlation**: Correlate logs, error messages, and state transitions to build a timeline of the failure.
- **Reproduction Case**: Define the minimal steps or test cases required to reliably reproduce the issue.

### Immediate Security & Vulnerability Assessment
- **Untrusted Input Flow**: Trace data from external entry points (CLI, UI, API) to sensitive sinks (DB, shell, filesystem, deserialization).
- **Trust & Auth Boundaries**: Verify where authentication, authorization, and fail-closed checks are enforced.
- **Sensitive Data Handling**: Search for hardcoded secrets, unencrypted logs, or insecure storage.

### Lightweight Formal Verification Triage (Risk-Based)
- **Trigger Conditions (Apply Only When High-Risk)**: Flag for lightweight formal verification when the blast radius involves:
  - Concurrent or asynchronous state machines (race conditions, ordering, deadlocks, re-entrancy)
  - Distributed/protocol transitions or multi-step workflow orchestration
  - Irreversible state mutations (billing, destructive operations) or fail-closed security/authz policy invariants
  - *(Skip for simple CRUD, UI/formatting, or stateless single-step scripts.)*
- **Non-Goal**: Full interactive theorem proving (e.g., Coq, Lean, Isabelle) is explicitly a **Non-Goal**.
- **Graceful Degradation**: If formal tools (`quint`, `z3`, etc.) are unavailable or time out, record the gap and route to Tier 2 Assumption-based PBT (`test-first`) and deterministic state-coverage tests rather than blocking.

---

## 9. Decide Next Action (Scoping the Slice)
- Decide the "next place to look" or "what to try next" in order to clarify the unknowns or prove a hypothesis.
- Scope the next step as a small, verifiable slice:
  - For bugs: create a minimal failing test (`TEST_FIRST`).
  - For uncertain paths or new contracts: build a minimal end-to-end tracer (`TRACER_BULLET`).
  - For large boundary changes: run an architecture pre-study (`ARCHITECTURE`).
