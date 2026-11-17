#!/usr/bin/env python3
"""
Why:
    Ensure `tools/orchestrator/arbiter.py` enforces the Floor Gate (excluding
    contract-test failures, CLI linter failures, and `STRUCTURAL_ADJUST` drift)
    and produces deterministic Arena comparison JSON ranked by KISS / diff size.

How:
    Create an isolated temporary git repository with 4 spike branches
    (`spike/simple`, `spike/verbose`, `spike/broken-test`, `spike/broken-cli`),
    run `arbiter.evaluate_candidate` and `arbiter.arbitrate`, test the CLI
    `--json` entrypoint via subprocess, and emit `[OBS]` lines per state.

State Table:
    | State / Scenario | Input / Condition | Expected Observable Result |
    |---|---|---|
    | ARBITER / FLOOR_GATE_AND_ARENA | 4 branches (`simple`, `verbose`, `broken-test`, `broken-cli`) | `status=ARBITRATION_SUCCESS`, `winner=spike/simple`, 2 excluded by Floor Gate |
    | ARBITER / MISSING_BRANCH | Non-existent branch `spike/does-not-exist` | `contract_test_passed=False`, `status=ALL_FAILED`, `winner=None` |
    | ARBITER / CLI_JSON_EXIT_CODES | `arbiter.py --json` with passing vs all-failing payloads | Exit 0 + Arena JSON on pass; Exit 1 + `ALL_FAILED` on fail |
"""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
ARBITER_PATH = REPO_ROOT / "tools" / "orchestrator" / "arbiter.py"

sys.path.insert(0, str(Path(__file__).resolve().parent))
from contract_test_utils import log_observation  # noqa: E402

sys.path.insert(0, str(REPO_ROOT / "tools" / "orchestrator"))
import arbiter  # noqa: E402


def _git(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=True,
    )


class ArbiterIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="arbiter_test_repo_"))
        _git(self.tmp_dir, "init", "-b", "main")
        _git(self.tmp_dir, "config", "user.email", "test@example.com")
        _git(self.tmp_dir, "config", "user.name", "Test User")

        # Baseline app, test, and CLI spec on main
        (self.tmp_dir / "app.py").write_text(
            "def greet(name: str) -> str:\n    return f'hello {name}'\n",
            encoding="utf-8",
        )
        (self.tmp_dir / "test_app.py").write_text(
            "import unittest\n"
            "from app import greet\n\n"
            "class AppTest(unittest.TestCase):\n"
            "    def test_greet(self):\n"
            "        self.assertEqual(greet('world'), 'hello world')\n\n"
            "if __name__ == '__main__':\n"
            "    unittest.main()\n",
            encoding="utf-8",
        )
        base_spec = {
            "name": "sample-cli",
            "flags": {"--verbose": {"required": False, "default": False}},
            "subcommands": {
                "run": {
                    "exit_codes": [0, 1],
                    "flags": {},
                }
            },
        }
        (self.tmp_dir / "cli_spec.json").write_text(
            json.dumps(base_spec, indent=2), encoding="utf-8"
        )
        _git(self.tmp_dir, "add", ".")
        _git(self.tmp_dir, "commit", "-m", "baseline")

        # 1. spike/simple: passes test & linter (NO_CHANGE), minimal diff
        _git(self.tmp_dir, "checkout", "-b", "spike/simple", "main")
        (self.tmp_dir / "app.py").write_text(
            "def greet(name: str) -> str:\n"
            "    clean = name.strip()\n"
            "    return f'hello {clean}'\n",
            encoding="utf-8",
        )
        _git(self.tmp_dir, "add", "app.py")
        _git(self.tmp_dir, "commit", "-m", "simple cleanup")

        # 2. spike/verbose: passes test, compatible CLI extension (MINOR_UPDATE), larger diff
        _git(self.tmp_dir, "checkout", "-b", "spike/verbose", "main")
        long_lines = "\n".join([f"    _x{i} = {i}" for i in range(35)])
        (self.tmp_dir / "app.py").write_text(
            "def greet(name: str) -> str:\n"
            f"{long_lines}\n"
            "    return f'hello {name}'\n",
            encoding="utf-8",
        )
        minor_spec = {
            "name": "sample-cli",
            "flags": {
                "--verbose": {"required": False, "default": False},
                "--format": {"required": False, "default": "json"},
            },
            "subcommands": {
                "run": {
                    "exit_codes": [0, 1],
                    "flags": {},
                }
            },
        }
        (self.tmp_dir / "cli_spec.json").write_text(
            json.dumps(minor_spec, indent=2), encoding="utf-8"
        )
        _git(self.tmp_dir, "add", ".")
        _git(self.tmp_dir, "commit", "-m", "verbose with compatible flag")

        # 3. spike/broken-test: fails real test_command
        _git(self.tmp_dir, "checkout", "-b", "spike/broken-test", "main")
        (self.tmp_dir / "app.py").write_text(
            "def greet(name: str) -> str:\n    return f'bye {name}'\n",
            encoding="utf-8",
        )
        _git(self.tmp_dir, "add", "app.py")
        _git(self.tmp_dir, "commit", "-m", "breaks test")

        # 4. spike/broken-cli: passes test_command, but breaks CLI contract (STRUCTURAL_ADJUST)
        _git(self.tmp_dir, "checkout", "-b", "spike/broken-cli", "main")
        broken_spec = {
            "name": "sample-cli",
            "flags": {},
            "subcommands": {},
        }
        (self.tmp_dir / "cli_spec.json").write_text(
            json.dumps(broken_spec, indent=2), encoding="utf-8"
        )
        _git(self.tmp_dir, "add", "cli_spec.json")
        _git(self.tmp_dir, "commit", "-m", "breaks cli contract")

        _git(self.tmp_dir, "checkout", "main")

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_real_evaluation_floor_gate_and_arena_output(self):
        """Evaluate real branches with test_command + CLI linter and verify Arena JSON."""
        test_cmd = f"{sys.executable} -m unittest test_app.py"
        branches = [
            "spike/broken-test",
            "spike/broken-cli",
            "spike/verbose",
            "spike/simple",
        ]
        results = [
            arbiter.evaluate_candidate(
                b,
                test_command=test_cmd,
                baseline_ref="main",
                repo_root=self.tmp_dir,
                cli_spec_path="cli_spec.json",
            )
            for b in branches
        ]

        by_branch = {r["branch"]: r for r in results}
        self.assertFalse(by_branch["spike/broken-test"]["contract_test_passed"])
        self.assertTrue(by_branch["spike/broken-cli"]["contract_test_passed"])
        self.assertFalse(by_branch["spike/broken-cli"]["cli_linter_passed"])
        self.assertEqual(by_branch["spike/broken-cli"]["drift"], "STRUCTURAL_ADJUST")
        self.assertEqual(by_branch["spike/verbose"]["drift"], "MINOR_UPDATE")
        self.assertEqual(by_branch["spike/simple"]["drift"], "NO_CHANGE")

        decision = arbiter.arbitrate(results)
        self.assertEqual(decision["status"], "ARBITRATION_SUCCESS")
        self.assertEqual(decision["winner"], "spike/simple")

        # Floor Gate checks
        self.assertEqual(
            set(decision["floor_gate"]["passed"]),
            {"spike/simple", "spike/verbose"},
        )
        excluded = {e["branch"]: e["reasons"] for e in decision["floor_gate"]["excluded"]}
        self.assertIn("contract_test_failed", excluded["spike/broken-test"])
        self.assertIn("cli_linter_failed", excluded["spike/broken-cli"])
        self.assertIn("structural_adjust_drift", excluded["spike/broken-cli"])

        # Arena comparison JSON checks
        comparisons = decision["arena"]["comparisons"]
        self.assertEqual(len(comparisons), 2)
        self.assertEqual(comparisons[0]["rank"], 1)
        self.assertEqual(comparisons[0]["branch"], "spike/simple")
        self.assertEqual(comparisons[1]["rank"], 2)
        self.assertEqual(comparisons[1]["branch"], "spike/verbose")

        for comp in comparisons:
            self.assertIn("kiss", comp)
            self.assertIn("score", comp["kiss"])
            self.assertIn("summary", comp["kiss"])
            self.assertIn("diff", comp)
            self.assertIn("lines", comp["diff"])
            self.assertIn("design_tradeoffs", comp)
            self.assertIn("strengths", comp["design_tradeoffs"])
            self.assertIn("risks", comp["design_tradeoffs"])

        self.assertGreater(
            comparisons[0]["kiss"]["score"], comparisons[1]["kiss"]["score"]
        )
        log_observation(
            "ARBITER/FLOOR_GATE_AND_ARENA",
            "arbiter.arbitrate([broken-test, broken-cli, verbose, simple])",
            f"status={decision['status']}, winner={decision['winner']}, passed={len(decision['floor_gate']['passed'])}, excluded={len(excluded)}",
        )

    def test_missing_branch_excluded_by_floor_gate(self):
        """Missing branch fails evaluation and is excluded by Floor Gate."""
        res = arbiter.evaluate_candidate(
            "spike/does-not-exist",
            test_command="true",
            baseline_ref="main",
            repo_root=self.tmp_dir,
        )
        self.assertFalse(res["contract_test_passed"])
        decision = arbiter.arbitrate([res])
        self.assertEqual(decision["status"], "ALL_FAILED")
        self.assertIsNone(decision["winner"])
        self.assertEqual(decision["floor_gate"]["excluded"][0]["branch"], "spike/does-not-exist")
        log_observation(
            "ARBITER/MISSING_BRANCH",
            "arbiter.evaluate_candidate('spike/does-not-exist')",
            f"contract_test_passed={res['contract_test_passed']}, status={decision['status']}, winner={decision['winner']}",
        )

    def test_cli_json_mode_and_exit_codes(self):
        """CLI --json mode outputs Arena JSON with exit 0 on pass and exit 1 on ALL_FAILED."""
        passing_payload = [
            {
                "branch": "spike/a",
                "contract_test_passed": True,
                "diff_lines": 12,
                "drift": "NO_CHANGE",
            },
            {
                "branch": "spike/b",
                "contract_test_passed": False,
                "diff_lines": 5,
                "drift": "NO_CHANGE",
            },
        ]
        json_in = self.tmp_dir / "candidates.json"
        json_out = self.tmp_dir / "arena.json"
        json_in.write_text(json.dumps(passing_payload), encoding="utf-8")

        proc = subprocess.run(
            [
                sys.executable,
                str(ARBITER_PATH),
                "--json",
                str(json_in),
                "--output",
                str(json_out),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        parsed = json.loads(proc.stdout)
        self.assertEqual(parsed["winner"], "spike/a")
        self.assertTrue(json_out.is_file())
        self.assertEqual(json.loads(json_out.read_text(encoding="utf-8"))["winner"], "spike/a")

        failing_payload = [
            {
                "branch": "spike/b",
                "contract_test_passed": False,
                "diff_lines": 5,
                "drift": "NO_CHANGE",
            }
        ]
        json_in.write_text(json.dumps(failing_payload), encoding="utf-8")
        fail_proc = subprocess.run(
            [sys.executable, str(ARBITER_PATH), "--json", str(json_in)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(fail_proc.returncode, 1)
        self.assertEqual(json.loads(fail_proc.stdout)["status"], "ALL_FAILED")
        log_observation(
            "ARBITER/CLI_JSON_EXIT_CODES",
            "python3 tools/orchestrator/arbiter.py --json <pass|fail>",
            f"pass_exit={proc.returncode} (winner={parsed['winner']}), fail_exit={fail_proc.returncode} (status=ALL_FAILED)",
        )


if __name__ == "__main__":
    unittest.main()
