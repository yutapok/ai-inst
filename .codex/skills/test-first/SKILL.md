---
name: Test-First Expansion
description: Procedure for test-first expansion across the test pyramid (Examples → Contracts → State Coverage & Assertions & Assumption-based PBT)
---

# Test-First Expansion Procedure

This is the process of nurturing the minimal "Tracer Bullet" into robust, production-ready code.

To maintain high reasoning speed, conserve agent tokens, and enable human mental debugging, you must strictly detail specifications and assign them to the proper test pyramid layer in the following order:

---

## 1. Test Pyramid & Responsibility Allocation

| Test Layer | Primary Target | Mechanism | Why / Characteristics |
|---|---|---|---|
| **Domain Unit Tests** | Core business logic, pure calculations, state transitions, invariants | In-memory function/method calls | **Blazing fast (< 0.1s)**, high density, exact localized stack traces, zero subprocess overhead. |
| **In-Process Contract Tests** | CLI/API adapters, flags, input validation, exit codes, output schemas | Callable CLI entrypoint (`app.Run(...)`) | Fast (< 0.5s), verifies public Surface Contracts, self-documenting typed contracts. |
| **Tracer E2E Tests** | End-to-end viability, OS wiring, process startup | External process execution (`subprocess.run`) | **Minimal count (1–2 cases)**, run only at milestones. |

---

## 2. Expansion Sequence: Examples → Contracts → State Coverage × Assertions × Assumption-based PBT

### Step 1: Add Examples (Happy Path)
- Add concrete, representative test cases demonstrating intended usage.
- Start with in-process CLI contract tests and domain unit tests for the standard happy path.

### Step 2: Enforce Contracts (Abnormal Flows & Boundary Validation)
- Add contract test cases for edge cases, missing arguments, invalid flags, authorization failures (fail-closed), and external failure modes.
- Verify that typed validation errors, error exit codes, and structured error responses adhere strictly to the observable Surface Contract.

### Step 3: State Coverage × Assertions × Assumption-based PBT (状態カバレッジ × 表明 × 仮定PBT)
Move beyond mere line/branch coverage by combining three complementary mechanisms:

1. **状態カバレッジ (State Coverage)**:
   - Enumerate all meaningful domain states and lifecycle transitions (e.g., `initial/empty`, `active`, `partial`, `error/retry`, `terminal`, `re-entrant/idempotent`).
   - Verify both **valid transitions** and **forbidden transition rejections** (state machines must reject illegal transitions without corrupting state).
   - Cover concurrency/order-sensitivity states where applicable (`go test -race` in Go, `pytest-asyncio` / task leak checks in Python).

2. **表明 (Assertions — Design by Contract)**:
   - Express **preconditions**, **postconditions**, and **state invariants** explicitly in tests and domain boundaries.
   - Prefer **structural, diff-friendly assertions** (exact model/dict/schema equality and exit-code checks) over brittle substring matching or implementation-coupled mocks.
   - Assert **immediate security properties** explicitly: unauthorized callers fail closed, untrusted input cannot reach raw shell/SQL/path sinks, and sensitive fields are redacted from logs/errors.

3. **仮定PBT (Assumption-based Property-Based Testing)**:
   - Use **assumptions** (`assume(...)` / preconditions / constrained generators) to define the valid input domain and state preconditions cleanly, preventing vacuous passes or degenerate shrinking.
   - Pair assumptions with universal **invariants** across all generated inputs:
     1. **Crash-Freedom Invariant**: Arbitrary string slices, flags, or payloads never cause an unhandled panic (Go) or unhandled exception (Python); they safely yield a controlled exit code (`0`, `1`, or `2`).
     2. **Schema Validity Invariant**: When `--json` (or structured output) is requested, stdout/stderr strictly conforms to the declared schema under all generated inputs.
     3. **Idempotence & State-Preservation Invariant**: Repeating a mutation/sync operation with identical parameters yields a consistent state without duplicate side effects, and failed operations leave state uncorrupted.
   - **PBT Tooling & Assumption Patterns**:
     - **Python (`hypothesis`)**: Use `@given(...)` with `assume(...)` or `st.builds(...).filter(...)`:
       ```python
       from hypothesis import assume, given, strategies as st

       @given(amount=st.integers(), balance=st.integers(min_value=0))
       def test_withdraw_preserves_non_negative_balance(amount: int, balance: int) -> None:
           # Assumption (仮定): only valid positive withdrawal within balance
           assume(0 < amount <= balance)
           new_balance = withdraw(balance, amount)
           # Assertion (表明): postcondition & invariant
           assert new_balance == balance - amount
           assert new_balance >= 0
       ```
     - **Go (`pgregory.net/rapid` / `testing/quick`)**: Use `rapid.Check` with `.Filter(...)` or explicit precondition guards (`if !precondition { t.Skip(...) }`) to enforce assumptions cleanly.

- Introduce defensive programming, encapsulation (private fields, read-only structures), and domain value objects to enforce invariants by construction.

---

## 2.5 Lightweight Formal Verification (2-Tier Extension)

When risk-based triggers apply, extend Step 3 with a **2-Tier Lightweight Formal Verification** workflow that bridges design-level specs to executable code tests.

### Trigger Conditions & Non-Goal
- **Risk-Based Triggers**: Apply only to high-risk targets — concurrent/async state machines, protocol/orchestration transitions, irreversible mutations, or fail-closed authz/policy invariants. Skip for standard CRUD or stateless helpers.
- **Non-Goal**: Full interactive theorem proving (Coq, Lean, Isabelle) is a **Non-Goal**. Keep all checks automated, bounded, and fast enough for local/CI loops.

### 2-Tier Approach
1. **Tier 1 — Model Checking & SMT Specification**:
   - Model state transitions, concurrency interleavings, and safety/liveness invariants in **Quint / TLA+**, or encode policy/constraint satisfiability in **Z3 (SMT)** to catch design counterexamples before or alongside implementation.
2. **Tier 2 — PBT Extension (Code-Level Bridge)**:
   - Translate Tier 1 preconditions (`assume`), state invariants, and postconditions directly into executable **Assumption-based PBT** (`hypothesis` / `rapid`) and concurrency/async checks (`go test -race`, `pytest-asyncio`) against the real implementation.

### Language & Tooling Mapping
| Target / Layer | Primary Tools | Role in 2-Tier Verification |
|---|---|---|
| **Go** (Primary) | `pgregory.net/rapid`, `testing/quick`, `go test -race` | Tier 2 PBT invariants & race detection |
| **Python** (Primary) | `hypothesis`, `pytest-asyncio`, `z3-solver` | Tier 2 PBT invariants, async leak checks & Tier 1 SMT |
| **Quint / TLA+** (Spec) | `quint`, `tlc` / `apalache` | Tier 1 state-machine & protocol model checking |
| **Z3** (SMT Solver) | `z3` / `z3-solver` | Tier 1 constraint, boundary & authz policy equivalence |
| **Rust / TS** (Secondary) | Rust: `proptest`, `kani`, `loom`; TS: `fast-check` | Tier 1 bounded/concurrency checking & Tier 2 PBT |

### Graceful Degradation
If Tier 1 tooling (`quint`, `z3`, `kani`) is not installed in the environment or exceeds a bounded timeout/state space:
- **Degrade down the ladder**: Tier 1 Model/SMT Check → Tier 2 Assumption-based PBT + race/async checks → Deterministic State-Coverage unit & contract tests.
- **Never fail open**: Do not silently drop invariants; record the degraded verification tier and reason in the test output or verification report.

---

## 3. Structure in Given / When / Then (GWT) Format & Package Visibility

All test code must be structured so that a human reviewer or an AI agent can execute it mentally (desk debugging) without inspecting implementation details, while providing immediate visibility into which packages and components are encompassed.

### 3.1 Dual-Layer GWT Clarity (Code + Terminal Output)

Test verification operates at two distinct layers:
1. **In Test Code (Mental Execution Guide)**:
   Explicit numbered section comments `# 1. Given: ...`, `# 2. When: ...`, `# 3. Then: ...` (or `// 1. Given: ...` in Go) guiding the reader through preconditions, invocation, and observable assertions.
2. **In Test Output (Specification Stream)**:
   A standard scenario banner printed to stdout during execution, allowing the observer to read the test run as an executable specification without reading the source code:
   ```text
   === CLI Contract Execution ===
   [Scenario]: SCN-001-HAPPY-PATH
   [Command]: mycli build --target=production
   [Encompassed Packages]: pkg/builder, pkg/config, cmd/mycli
   [GWT Scenario]:
     Given: Production build configuration exists with valid schema
     When:  Running 'mycli build --target=production'
     Then:  Exit code 0 and release artifact created with matching checksum
   ```

### 3.2 Encompassed Packages Summary

A test suite must aggregate all verified packages and print a deduplicated summary at suite teardown. This proves immediately which subsystems and modules were exercised by the contract tests:

```text
=== CLI Contract: Encompassed Packages Summary ===
  - cmd/mycli
  - pkg/builder
  - pkg/config
===================================================
```

### 3.3 Reference Implementation Snippets (Dual-First-Class: Python & Go)

#### Python (`unittest` / `pytest`) Pattern:
```python
class CliContractTests(unittest.TestCase):
    _encompassed_packages: set = set()

    @classmethod
    def tearDownClass(cls) -> None:
        super().tearDownClass()
        if cls._encompassed_packages:
            print("\n=== CLI Contract: Encompassed Packages Summary ===")
            for pkg in sorted(cls._encompassed_packages):
                print(f"  - {pkg}")
            print("===================================================\n")

    def report_scenario(self, scenario_id: str, command: str, packages: list, given: str, when: str, then: str) -> None:
        for pkg in packages:
            self._encompassed_packages.add(pkg)
        print(f"\n=== CLI Contract Execution ===")
        print(f"[Scenario]: {scenario_id}")
        print(f"[Command]: {command}")
        print(f"[Encompassed Packages]: {', '.join(packages)}")
        print(f"[GWT Scenario]:\n  Given: {given}\n  When:  {when}\n  Then:  {then}")

    def test_build_production(self) -> None:
        # 1. Given: Production build configuration exists
        self.report_scenario(
            scenario_id="SCN-001-BUILD-PROD",
            command="mycli build --target=production",
            packages=["cmd/mycli", "pkg/builder"],
            given="Valid production config exists",
            when="Executing 'mycli build --target=production'",
            then="Exits code 0 and outputs production manifest",
        )
        # 2. When: Invoking CLI in-process
        result = app.run(["build", "--target=production"])
        # 3. Then: Assert observable contract
        self.assertEqual(result.exit_code, 0)
```

#### Go (`testing.T`) Pattern:
```go
var (
    mu                  sync.Mutex
    encompassedPackages = make(map[string]bool)
)

func ReportScenario(t *testing.T, scenarioID, command string, packages []string, given, when, then string) {
    t.Helper()
    mu.Lock()
    for _, pkg := range packages {
        encompassedPackages[pkg] = true
    }
    mu.Unlock()

    fmt.Printf("\n=== CLI Contract Execution ===\n")
    fmt.Printf("[Scenario]: %s\n[Command]: %s\n[Encompassed Packages]: %s\n", scenarioID, command, strings.Join(packages, ", "))
    fmt.Printf("[GWT Scenario]:\n  Given: %s\n  When:  %s\n  Then:  %s\n", given, when, then)
}

func TestMain(m *testing.M) {
    exitCode := m.Run()
    if len(encompassedPackages) > 0 {
        fmt.Printf("\n=== CLI Contract: Encompassed Packages Summary ===\n")
        var pkgs []string
        for pkg := range encompassedPackages {
            pkgs = append(pkgs, pkg)
        }
        sort.Strings(pkgs)
        for _, pkg := range pkgs {
            fmt.Printf("  - %s\n", pkg)
        }
        fmt.Printf("===================================================\n\n")
    }
    os.Exit(exitCode)
}
```

---

## 4. Autonomous Inner Loop Rules

- **Run Fast Tests Autonomously**: In your `TEST_FIRST` loop, run Domain Unit Tests and In-Process Contract Tests after every logical edit.
- **Diff-Friendly Assertions**: Use structured comparisons (e.g., dict equality, model equality) that yield concise diffs on failure, rather than substring checks on unstructured logs.
- **Avoid Spec Gaming**: If a test fails, fix the internal implementation. Never weaken or delete assertions or relax PBT assumptions simply to make tests pass.
