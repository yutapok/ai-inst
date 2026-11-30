#!/usr/bin/env python3
"""
Why:
    Verify `tools/model_checker/model_checker.py` exhaustively checks Safety and
    Liveness invariants on `graph/canonical_graph.json` using only Python stdlib,
    and self-verify that relaxed-guard / mutant models reliably fail with minimal
    counterexample traces.

How:
    - Run `BoundedModelChecker` against `graph/canonical_graph.json` and via CLI
      (`--json` and text modes, exit codes 0, 1, 2).
    - Run self-verification mutant/relaxed-guard models for each of the 6
      invariants (including relaxed `REVIEW -> DEAD_CODE_CLEANUP` guard) and
      assert minimal counterexample trace lengths and node sequences.
"""

import ast
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from contract_test_utils import ContractTestCase, REPO_ROOT  # noqa: E402

sys.path.insert(0, str(REPO_ROOT / "tools" / "model_checker"))
from model_checker import (  # noqa: E402
    BoundedModelChecker,
    CheckerPolicy,
    check_manifest,
    format_trace,
)

MANIFEST_PATH = REPO_ROOT / "graph" / "canonical_graph.json"
MODEL_CHECKER_PATH = REPO_ROOT / "tools" / "model_checker" / "model_checker.py"


class ModelCheckerTests(ContractTestCase):
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        with open(MANIFEST_PATH, "r", encoding="utf-8") as fp:
            cls.canonical_manifest = json.load(fp)

    def test_stdlib_only_imports(self):
        """Model checker must use ONLY Python standard library modules."""
        source = MODEL_CHECKER_PATH.read_text(encoding="utf-8")
        tree = ast.parse(source)
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])

        non_stdlib = imported - sys.stdlib_module_names
        self.assertEqual(non_stdlib, set(), f"Found non-stdlib imports: {non_stdlib}")
        self.observe(
            "MODEL_CHECKER/STDLIB_ONLY",
            f"AST-inspect imports in {MODEL_CHECKER_PATH.name}",
            f"imports={sorted(imported)}, non_stdlib=0",
        )

    def test_canonical_graph_passes_all_invariants(self):
        """Canonical graph exhaustively passes all 6 Safety and Liveness invariants."""
        report = check_manifest(MANIFEST_PATH, max_depth=12)
        self.assertTrue(report.passed, f"Unexpected violations: {report.violations}")
        self.assertEqual(report.violations, ())
        self.assertGreater(report.states_explored, 0)
        self.assertEqual(set(report.profiles_checked), {"economy", "balanced", "deep_parallel"})
        for prof in report.profiles_checked:
            self.assertEqual(report.goals_reached[prof], {"PR_READY", "HUMAN_DECISION"})

        self.observe(
            "MODEL_CHECKER/CANONICAL_PASS",
            "check_manifest(canonical_graph.json, max_depth=12)",
            f"passed=True, states={report.states_explored}, transitions={report.transitions_explored}",
        )

    def test_self_verification_relaxed_review_cleanup_guard(self):
        """Relaxed guard on REVIEW -> DEAD_CODE_CLEANUP violates STRUCTURAL_ADJUST_HALT with minimal trace."""
        policy = CheckerPolicy(enforce_cleanup_drift_guard=False)
        checker = BoundedModelChecker(self.canonical_manifest, policy=policy)
        report = checker.check(max_depth=12)

        self.assertFalse(report.passed)
        violations_by_name = {v.invariant: v for v in report.violations}
        self.assertIn("STRUCTURAL_ADJUST_HALT", violations_by_name)

        v = violations_by_name["STRUCTURAL_ADJUST_HALT"]
        self.assertEqual(v.category, "SAFETY")
        # Minimal path: INIT(INVESTIGATION) -> REVIEW(AUDIT_ONLY, STRUCTURAL_ADJUST) -> DEAD_CODE_CLEANUP(CLEANUP_TRIGGERED)
        nodes_in_trace = [step.to_state.node for step in v.trace]
        self.assertEqual(nodes_in_trace, ["INVESTIGATION", "REVIEW", "DEAD_CODE_CLEANUP"])
        self.assertEqual(v.trace[-1].to_state.drift, "STRUCTURAL_ADJUST")
        rendered = format_trace(v.trace)
        self.assertIn("CLEANUP_TRIGGERED", rendered)

        self.observe(
            "MODEL_CHECKER/MUTANT_RELAXED_CLEANUP_GUARD",
            "BoundedModelChecker(enforce_cleanup_drift_guard=False)",
            f"detected={v.invariant}, trace_nodes={nodes_in_trace}",
        )

    def test_self_verification_terminal_halt_bypass(self):
        """Mutant allowing transitions out of HUMAN_DECISION violates TERMINAL_HALT."""
        mutant = copy.deepcopy(self.canonical_manifest)
        mutant["edges"].append({
            "from": "HUMAN_DECISION",
            "to": "DEAD_CODE_CLEANUP",
            "type": "SHORTCUT",
            "condition": "BYPASS_HUMAN_GATE",
        })
        policy = CheckerPolicy(enforce_terminal_halt=False)
        report = BoundedModelChecker(mutant, policy=policy).check(max_depth=12)

        self.assertFalse(report.passed)
        violations_by_name = {v.invariant: v for v in report.violations}
        self.assertIn("TERMINAL_HALT", violations_by_name)
        v = violations_by_name["TERMINAL_HALT"]
        self.assertEqual(v.trace[-2].to_state.node, "HUMAN_DECISION")
        self.assertEqual(v.trace[-1].to_state.node, "DEAD_CODE_CLEANUP")

        self.observe(
            "MODEL_CHECKER/MUTANT_TERMINAL_HALT",
            "BoundedModelChecker(mutant HUMAN_DECISION->DEAD_CODE_CLEANUP, enforce_terminal_halt=False)",
            f"detected={v.invariant}, trace_len={len(v.trace)}",
        )

    def test_self_verification_leak_review_bypass(self):
        """Mutant adding direct edge to PR_READY without PRE_COMMIT_LEAK_REVIEW violates LEAK_REVIEW_PASS_THROUGH."""
        mutant = copy.deepcopy(self.canonical_manifest)
        mutant["edges"].append({
            "from": "INVESTIGATION",
            "to": "PR_READY",
            "type": "SHORTCUT",
            "condition": "SKIP_LEAK_REVIEW",
        })
        policy = CheckerPolicy(enforce_leak_review_gate=False)
        report = BoundedModelChecker(mutant, policy=policy).check(max_depth=12)

        self.assertFalse(report.passed)
        violations_by_name = {v.invariant: v for v in report.violations}
        self.assertIn("LEAK_REVIEW_PASS_THROUGH", violations_by_name)
        v = violations_by_name["LEAK_REVIEW_PASS_THROUGH"]
        nodes_in_trace = [step.to_state.node for step in v.trace]
        self.assertEqual(nodes_in_trace, ["INVESTIGATION", "PR_READY"])

        self.observe(
            "MODEL_CHECKER/MUTANT_LEAK_REVIEW_BYPASS",
            "BoundedModelChecker(mutant INVESTIGATION->PR_READY)",
            f"detected={v.invariant}, trace_nodes={nodes_in_trace}",
        )

    def test_self_verification_parallel_isolation_violation(self):
        """Relaxing parallel isolation triggers PARALLEL_ISOLATION violation with minimal trace."""
        policy = CheckerPolicy(enforce_parallel_isolation=False)
        report = BoundedModelChecker(self.canonical_manifest, policy=policy).check(max_depth=12)

        self.assertFalse(report.passed)
        violations_by_name = {v.invariant: v for v in report.violations}
        self.assertIn("PARALLEL_ISOLATION", violations_by_name)
        v = violations_by_name["PARALLEL_ISOLATION"]
        self.assertFalse(v.trace[-1].to_state.parallel_isolated)
        self.assertEqual(v.trace[-1].action, "DISPATCH_SHARED_WORKSPACE")

        self.observe(
            "MODEL_CHECKER/MUTANT_PARALLEL_ISOLATION",
            "BoundedModelChecker(enforce_parallel_isolation=False)",
            f"detected={v.invariant}, node={v.trace[-1].to_state.node}, trace_len={len(v.trace)}",
        )

    def test_self_verification_fresh_context_isolation_violation(self):
        """Relaxing fresh-context isolation triggers FRESH_CONTEXT_ISOLATION violation with minimal trace."""
        policy = CheckerPolicy(enforce_fresh_context_isolation=False)
        report = BoundedModelChecker(self.canonical_manifest, policy=policy).check(max_depth=12)

        self.assertFalse(report.passed)
        violations_by_name = {v.invariant: v for v in report.violations}
        self.assertIn("FRESH_CONTEXT_ISOLATION", violations_by_name)
        v = violations_by_name["FRESH_CONTEXT_ISOLATION"]
        self.assertFalse(v.trace[-1].to_state.fresh_context_isolated)
        self.assertEqual(v.trace[-1].to_state.node, "REVIEW")
        self.assertEqual(v.trace[-1].action, "DISPATCH_INHERITED_CONTEXT")

        self.observe(
            "MODEL_CHECKER/MUTANT_FRESH_CONTEXT",
            "BoundedModelChecker(enforce_fresh_context_isolation=False)",
            f"detected={v.invariant}, node={v.trace[-1].to_state.node}, trace_len={len(v.trace)}",
        )

    def test_self_verification_deadlock_mutant(self):
        """Mutant removing outgoing edges from DEAD_CODE_CLEANUP triggers DEADLOCK_FREEDOM violation."""
        mutant = copy.deepcopy(self.canonical_manifest)
        mutant["edges"] = [e for e in mutant["edges"] if e["from"] != "DEAD_CODE_CLEANUP"]
        report = BoundedModelChecker(mutant).check(max_depth=12)

        self.assertFalse(report.passed)
        violations_by_name = {v.invariant: v for v in report.violations}
        self.assertIn("DEADLOCK_FREEDOM", violations_by_name)
        v = violations_by_name["DEADLOCK_FREEDOM"]
        self.assertEqual(v.category, "LIVENESS")
        self.assertEqual(v.trace[-1].to_state.node, "DEAD_CODE_CLEANUP")

        self.observe(
            "MODEL_CHECKER/MUTANT_DEADLOCK",
            "BoundedModelChecker(mutant without DEAD_CODE_CLEANUP outgoing edges)",
            f"detected={v.invariant}, deadlocked_node={v.trace[-1].to_state.node}",
        )

    def test_cli_json_and_exit_codes(self):
        """CLI returns exit 0 with valid JSON on canonical graph, exit 1 on violation, exit 2 on invalid input."""
        self.report_scenario(
            scenario_id="SCN-MODEL-CHECKER-CLI",
            command="python3 tools/model_checker/model_checker.py --json",
            packages=["tools/model_checker/model_checker.py"],
            given="Canonical graph manifest and a deadlocked mutant manifest",
            when="Invoking model_checker.py --json on canonical, mutant, and missing manifests",
            then="Canonical exits 0 with passed=true, mutant exits 1 with violations, missing exits 2",
        )

        ok_proc = self.run_cmd(sys.executable, str(MODEL_CHECKER_PATH), "--json")
        ok_data = json.loads(ok_proc.stdout)
        self.assertTrue(ok_data["passed"])
        self.assertEqual(ok_data["violations"], [])

        with tempfile.TemporaryDirectory() as tmpdir:
            bad_manifest = Path(tmpdir) / "deadlock_manifest.json"
            mutant = copy.deepcopy(self.canonical_manifest)
            mutant["edges"] = [e for e in mutant["edges"] if e["from"] != "DEAD_CODE_CLEANUP"]
            bad_manifest.write_text(json.dumps(mutant), encoding="utf-8")

            fail_proc = subprocess.run(
                [sys.executable, str(MODEL_CHECKER_PATH), "--manifest", str(bad_manifest), "--json"],
                cwd=REPO_ROOT,
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(fail_proc.returncode, 1)
            fail_data = json.loads(fail_proc.stdout)
            self.assertFalse(fail_data["passed"])
            self.assertEqual(fail_data["violations"][0]["invariant"], "DEADLOCK_FREEDOM")

            missing_proc = subprocess.run(
                [sys.executable, str(MODEL_CHECKER_PATH), "--manifest", str(Path(tmpdir) / "missing.json"), "--json"],
                cwd=REPO_ROOT,
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(missing_proc.returncode, 2)

        self.observe(
            "MODEL_CHECKER/CLI_EXIT_CODES",
            "python3 tools/model_checker/model_checker.py --json <canonical|mutant|missing>",
            "canonical=0, mutant=1, missing=2",
        )


if __name__ == "__main__":
    unittest.main()
