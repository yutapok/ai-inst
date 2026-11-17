#!/usr/bin/env python3
"""
Why:
    Ensure `make help` and all Codex installation targets (`install-codex`,
    `install-home-codex-core`, `install-home-codex`) uphold their observable
    deployment contracts: Core 7 skills present, obsolete skills absent,
    stale files purged on full install, and historical reports backed up and
    preserved without data loss.

How:
    Execute real `make` targets via subprocess against isolated temporary
    destination and `HOME` directories, asserting exit codes, stdout markers,
    filesystem layout, and rule/skill content invariants, and emitting `[OBS]`
    observations for each state.

State Table:
    | State / Scenario | Input / Condition | Expected Observable Result |
    |---|---|---|
    | SCN-001 / MAKE_HELP | `make help` in repo root | Exit 0; stdout lists all 8 Codex/Antigravity/Claude install targets |
    | SCN-002 / INSTALL_CODEX_PROJECT | `make install-codex DEST=<clean_dir>` | Exit 0; `.codex/` has AGENTS.md, config.toml, Core 7 skills, agents, report-contract; 0 obsolete skills |
    | SCN-003a / INSTALL_HOME_CODEX_CORE | `make install-home-codex-core` with isolated `HOME` | Exit 0; Core 7 skills + report-contract installed; no `config.toml` or `agents/` |
    | SCN-003b / INSTALL_HOME_CODEX_FULL | `make install-home-codex` over `HOME` with stale `agents/obsolete.txt` | Exit 0; stale file purged; full suite (`config.toml`, `agents/tester.toml`, Core 7) installed |
    | SCN-007 / BACKUP_PRESERVATION | `make install-home-codex-core` over existing `~/.codex/reports/session_log_001.jsonl` | Exit 0; 1 `.codex.backup.*` created with report copy; original report preserved verbatim |
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from contract_test_utils import ContractTestCase  # noqa: E402


CORE_7_SKILLS = [
    "investigation",
    "tracer-bullet",
    "test-first",
    "review",
    "architecture",
    "dead-code-cleanup",
    "pre-commit-leak-review",
]
DELETED_SKILLS = ["cli-contract", "planner", "report-observability"]


class CodexInstallContractTests(ContractTestCase):
    def test_make_help_advertises_codex_targets(self) -> None:
        self.report_scenario(
            scenario_id="SCN-001-MAKE-HELP",
            command="make help",
            packages=["Makefile"],
            given="Makefile defines project targets and installation hooks",
            when="Running 'make help' in repository root",
            then="Standard installation targets for codex, antigravity, and claude are advertised",
        )
        proc = self.run_cmd("make", "help")
        expected_targets = [
            "make install-codex",
            "make install-home-codex-core",
            "make install-home-codex",
            "make install-home-codex-minimal",
            "make install-antigravity",
            "make install-home-antigravity",
            "make install-claude",
            "make install-home-claude",
        ]
        for target in expected_targets:
            self.assertIn(target, proc.stdout)

        self.observe(
            "SCN-001/MAKE_HELP",
            "make help",
            f"exit={proc.returncode}, advertised_targets={len(expected_targets)}/8 verified in stdout",
        )

    def test_install_codex_copies_required_contract_files(self) -> None:
        self.report_scenario(
            scenario_id="SCN-002-INSTALL-CODEX",
            command="make install-codex DEST=<dest>",
            packages=[
                ".codex/AGENTS.md",
                ".codex/skills (Core 7)",
                ".codex/report-contract/README.md",
                ".codex/agents/*.toml",
            ],
            given="Clean destination directory and fresh installation target",
            when="Executing 'make install-codex DEST=<dest>'",
            then="Target directory contains AGENTS.md, config.toml, Core 7 skills, report contracts, and agent definitions with zero obsolete skills",
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            dest = Path(tmpdir) / "dest"
            dest.mkdir()
            proc = self.run_cmd("make", "install-codex", f"DEST={dest}")
            self.assertIn("Installation complete. Target project is now ready for Codex.", proc.stdout)

            codex_root = dest / ".codex"
            self.assertTrue((codex_root / "AGENTS.md").exists())
            self.assertTrue((codex_root / "config.toml").exists())
            self.assertTrue((codex_root / "report-contract" / "README.md").exists())
            self.assertTrue((codex_root / "reports").exists())
            self.assertTrue((codex_root / "agents" / "architect.toml").exists())
            self.assertTrue((codex_root / "agents" / "tracer.toml").exists())

            for skill in CORE_7_SKILLS:
                self.assertTrue(
                    (codex_root / "skills" / skill / "SKILL.md").exists(),
                    f"Core skill {skill} missing from .codex/skills/",
                )
            for skill in DELETED_SKILLS:
                self.assertFalse(
                    (codex_root / "skills" / skill).exists(),
                    f"Obsolete skill {skill} still present in .codex/skills/",
                )

            self.assert_contains(codex_root / "AGENTS.md", "Core 7 Skills & State Machine")
            self.assert_contains(codex_root / "AGENTS.md", "stateDiagram-v2")
            self.assert_contains(codex_root / "AGENTS.md", "次のステップ:")
            self.assert_contains(
                codex_root / "skills" / "tracer-bullet" / "SKILL.md",
                "Lock the Observable Contract First",
            )
            self.assert_contains(
                codex_root / "skills" / "test-first" / "SKILL.md",
                "Property-Based Testing",
            )
            self.assert_contains(
                codex_root / "skills" / "dead-code-cleanup" / "SKILL.md",
                "`DELETE`, `MERGE`, `INLINE`, `SIMPLIFY`, or `KEEP`",
            )
            self.assert_contains(
                codex_root / "skills" / "investigation" / "SKILL.md",
                "Canvas-Native Mermaid Artifact Output",
            )

            self.observe(
                "SCN-002/INSTALL_CODEX_PROJECT",
                "make install-codex DEST=<clean_dir>",
                f"exit={proc.returncode}, core_skills={len(CORE_7_SKILLS)}/7 present, obsolete_skills=0, AGENTS.md+config.toml+agents/*.toml verified",
            )

    def test_install_home_codex_variants_copy_expected_files(self) -> None:
        self.report_scenario(
            scenario_id="SCN-003-INSTALL-HOME-CODEX-VARIANTS",
            command="make install-home-codex-core && make install-home-codex",
            packages=[
                ".codex/skills",
                ".codex/agents",
                ".codex/report-contract",
            ],
            given="Isolated user HOME directory with optional stale legacy configurations",
            when="Executing 'make install-home-codex-core' followed by 'make install-home-codex'",
            then="Home .codex is configured with Core skills, config, agents, and report contracts without legacy obsolete files",
        )
        with tempfile.TemporaryDirectory() as tmp_home:
            env = os.environ.copy()
            env["HOME"] = tmp_home

            proc_core = self.run_cmd("make", "install-home-codex-core", env=env)
            self.assertIn("Core home installation complete. Codex is now globally configured", proc_core.stdout)

            home_codex = Path(tmp_home) / ".codex"
            self.assertTrue((home_codex / "AGENTS.md").exists())
            self.assertTrue((home_codex / "skills" / "investigation" / "SKILL.md").exists())
            self.assertTrue((home_codex / "skills" / "dead-code-cleanup" / "SKILL.md").exists())
            self.assertTrue((home_codex / "skills" / "pre-commit-leak-review" / "SKILL.md").exists())
            self.assertFalse((home_codex / "skills" / "planner").exists())
            self.assertFalse((home_codex / "skills" / "cli-contract").exists())
            self.assertTrue((home_codex / "report-contract" / "README.md").exists())
            self.assertTrue((home_codex / "reports").exists())
            self.assertFalse((home_codex / "config.toml").exists())
            self.assertFalse((home_codex / "agents").exists())

            self.observe(
                "SCN-003a/INSTALL_HOME_CODEX_CORE",
                "HOME=<tmp> make install-home-codex-core",
                f"exit={proc_core.returncode}, AGENTS.md+skills+report-contract installed, config.toml=absent, agents=absent",
            )

        with tempfile.TemporaryDirectory() as tmp_home:
            env = os.environ.copy()
            env["HOME"] = tmp_home

            stale = Path(tmp_home) / ".codex"
            (stale / "agents").mkdir(parents=True)
            (stale / "agents" / "obsolete.txt").write_text("old", encoding="utf-8")

            proc_full = self.run_cmd("make", "install-home-codex", env=env)
            self.assertIn("Home installation complete. Codex is now globally configured", proc_full.stdout)

            home_codex = Path(tmp_home) / ".codex"
            self.assertTrue((home_codex / "AGENTS.md").exists())
            self.assertTrue((home_codex / "config.toml").exists())
            self.assertTrue((home_codex / "skills" / "test-first" / "SKILL.md").exists())
            self.assertTrue((home_codex / "skills" / "dead-code-cleanup" / "SKILL.md").exists())
            self.assertTrue((home_codex / "report-contract" / "run-log.sample.jsonl").exists())
            self.assertTrue((home_codex / "reports").exists())
            self.assertTrue((home_codex / "agents" / "tester.toml").exists())
            self.assertFalse((home_codex / "agents" / "obsolete.txt").exists())

            self.observe(
                "SCN-003b/INSTALL_HOME_CODEX_FULL",
                "HOME=<tmp_with_stale> make install-home-codex",
                f"exit={proc_full.returncode}, obsolete.txt purged=True, config.toml+agents/tester.toml+skills installed",
            )

    def test_install_home_codex_preserves_reports_and_creates_backup(self) -> None:
        self.report_scenario(
            scenario_id="SCN-007-BACKUP-PRESERVATION",
            command="make install-home-codex-core",
            packages=[
                ".codex/reports",
                ".codex.backup.*",
            ],
            given="Pre-existing ~/.codex directory containing historical reports and configurations",
            when="Executing 'make install-home-codex-core' over existing configuration",
            then="Timestamped backup is created and historical reports are preserved without data loss",
        )
        with tempfile.TemporaryDirectory() as tmp_home:
            env = os.environ.copy()
            env["HOME"] = tmp_home

            existing_codex = Path(tmp_home) / ".codex"
            reports_dir = existing_codex / "reports"
            reports_dir.mkdir(parents=True)
            report_file = reports_dir / "session_log_001.jsonl"
            report_file.write_text('{"event": "task_completed"}', encoding="utf-8")

            proc = self.run_cmd("make", "install-home-codex-core", env=env)
            self.assertEqual(proc.returncode, 0)
            self.assertIn("Backing up existing", proc.stdout)

            backups = list(Path(tmp_home).glob(".codex.backup.*"))
            self.assertEqual(len(backups), 1, "Backup directory was not created!")
            self.assertTrue((backups[0] / "reports" / "session_log_001.jsonl").exists())

            self.assertTrue(report_file.exists(), "Existing reports were deleted!")
            self.assertEqual(report_file.read_text(encoding="utf-8"), '{"event": "task_completed"}')

            self.observe(
                "SCN-007/BACKUP_PRESERVATION",
                "HOME=<existing_codex> make install-home-codex-core",
                f"exit={proc.returncode}, backups_created={len(backups)}, report_preserved=True",
            )


if __name__ == "__main__":
    unittest.main()
