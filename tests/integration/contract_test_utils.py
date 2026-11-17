"""Shared utilities for contract-unit integration tests.

Not a test module itself (does not match unittest's ``test_*.py`` discovery
pattern). Provides a common ``ContractTestCase`` base class for:
- Subprocess command execution with contextual failure diagnostics.
- GWT scenario and encompassed-package reporting.
- Standardized ``[OBS] <Contract/State>: Run this: ... -> What happened: ...``
  runtime observation output.
"""

import subprocess
import unittest
from pathlib import Path
from typing import Dict, Optional

REPO_ROOT = Path(__file__).resolve().parents[2]


def log_observation(contract_state: str, run_this: str, what_happened: str) -> None:
    """Print a structured concrete observation line for test execution logs."""
    print(f"[OBS] {contract_state}: Run this: {run_this} -> What happened: {what_happened}")


class ContractTestCase(unittest.TestCase):
    maxDiff = None
    _encompassed_packages: set = set()

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls._encompassed_packages = set()

    @classmethod
    def tearDownClass(cls) -> None:
        super().tearDownClass()
        if cls._encompassed_packages:
            print("\n=== CLI Contract: Encompassed Packages Summary ===")
            for pkg in sorted(cls._encompassed_packages):
                print(f"  - {pkg}")
            print("===================================================\n")

    def observe(self, contract_state: str, run_this: str, what_happened: str) -> None:
        """Emit a concrete [OBS] line for the current test scenario."""
        log_observation(contract_state, run_this, what_happened)

    def report_scenario(
        self,
        scenario_id: str,
        command: str,
        packages: list,
        given: str,
        when: str,
        then: str,
    ) -> None:
        for pkg in packages:
            type(self)._encompassed_packages.add(pkg)
        pkgs_str = ", ".join(packages)
        print("\n=== CLI Contract Execution ===")
        print(f"[Scenario]: {scenario_id}")
        print(f"[Command]: {command}")
        print(f"[Encompassed Packages]: {pkgs_str}")
        print("[GWT Scenario]:")
        print(f"  Given: {given}")
        print(f"  When:  {when}")
        print(f"  Then:  {then}")

    def run_cmd(self, *args: str, env: Optional[Dict[str, str]] = None) -> subprocess.CompletedProcess:
        proc = subprocess.run(
            args,
            cwd=REPO_ROOT,
            env=env,
            text=True,
            capture_output=True,
            check=False,
        )
        if proc.returncode != 0:
            self.fail(
                f"command failed: {' '.join(args)}\n"
                f"exit={proc.returncode}\nstdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
            )
        return proc

    def assert_contains(self, path: Path, expected: str) -> None:
        content = path.read_text(encoding="utf-8")
        self.assertIn(expected, content, f"{path} did not contain expected text: {expected}")
