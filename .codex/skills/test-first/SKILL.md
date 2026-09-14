---
name: Test-First Expansion
description: Procedure for test-first expansion across the test pyramid (Examples → Contracts → Invariants)
---

# Test-First Expansion Procedure

This skill stands on its own. Use it after a minimal path already works and the next step is to harden behavior with additional tests and structured refactoring.

This is the process of nurturing an already-working tracer bullet into robust, production-ready code.

To maintain high reasoning speed, conserve agent tokens, and enable human mental debugging, you must strictly detail specifications and assign them to the proper test pyramid layer in the following order:

---

## Start Gate

Before using this skill, verify that one of the following is true:

- A tracer bullet already proves the happy path end-to-end
- The change is a local, well-understood bug fix on an already-working path
- The work is primarily test expansion without changing the main execution shape
- If the task changes a public contract, the `Contract Review:` block has already been shown and every line is resolved or explicitly approved by the human

If none of these are true, do not proceed with broad test-first expansion yet. Return to investigation or tracer-bullet work first.

---

## 1. Test Pyramid & Responsibility Allocation

| Test Layer | Primary Target | Mechanism | Why / Characteristics |
|---|---|---|---|
| **Domain Unit Tests** | Core business logic, pure calculations, invariants, complex branching | In-memory function/method calls | **Blazing fast (< 0.1s)**, high density, exact localized stack traces, zero subprocess overhead. |
| **In-Process Contract Tests** | CLI/API adapters, flags, input validation, exit codes, output schemas | Callable CLI entrypoint (`app.Run(...)`) | Fast (< 0.5s), verifies public boundaries, self-documenting typed contracts. |
| **Tracer E2E Tests** | End-to-end viability, OS wiring, process startup | External process execution (`subprocess.run`) | **Minimal count (1–2 cases)**, run only at milestones. |

---

## 2. Expansion Sequence: Examples → Contracts → Invariants

### Step 1: Add Examples (Happy Path)
- Add concrete, representative test cases demonstrating intended usage.
- Start with in-process CLI contract tests and domain unit tests for the standard happy path.

### Step 2: Enforce Contracts (Abnormal Flows & Boundary Validation)
- Add contract test cases for edge cases, missing arguments, invalid flags, and external failure modes.
- Verify that typed validation errors, error exit codes, and structured error responses adhere strictly to the observable boundary specification.

### Step 3: Protect Invariants (Property-Based Testing & Domain Encapsulation)
- Write domain unit tests and Property-Based Tests (PBT) that protect invariants—conditions that must always remain true across the entire system regardless of external input (e.g., state machines cannot perform invalid transitions, balances cannot be negative, CLI never panics on arbitrary fuzz inputs).
- **Core CLI/Domain Invariants to Test with PBT**:
  1. **Crash-Freedom Invariant**: Arbitrary string slices or flags passed to the CLI never cause an unhandled panic (Go) or unhandled exception (Python); they must safely yield a controlled exit code (0, 1, or 2).
  2. **Schema Validity Invariant**: When `--json` is requested, the stdout/stderr payload is guaranteed to strictly conform to the declared JSON schema under all generated inputs.
  3. **Idempotence Invariant**: Running a mutation or synchronization command twice with identical parameters yields a consistent state and does not create duplicate side effects.
- **PBT Tooling**:
  - **Go**: `testing/quick` (standard library) or `pgregory.net/rapid`
  - **Python**: `hypothesis`
- Introduce defensive programming, encapsulation (private fields, read-only structures), and domain value objects to enforce invariants by construction.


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
- **Avoid Spec Gaming**: If a test fails, fix the internal implementation. Never weaken or delete assertions simply to make tests pass.

At a meaningful checkpoint, hand off to the planner skill so the next action is explicit.
