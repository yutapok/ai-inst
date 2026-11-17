#!/usr/bin/env python3
"""
Why:
    Ensure Claude Code project and global installation targets (`install-claude`,
    `install-home-claude`) deploy root `CLAUDE.md`, `.claude/CLAUDE.md`, and
    Core 7 skills while creating timestamped backups of pre-existing `~/.claude/`.

How:
    Execute real `make` targets via subprocess against isolated temporary
    destination and `HOME` directories, verifying file layout, backup
    preservation, rule/skill content markers, and emitting `[OBS]` observations.

State Table:
    | State / Scenario | Input / Condition | Expected Observable Result |
    |---|---|---|
    | SCN-009 / INSTALL_CLAUDE_PROJECT | `make install-claude DEST=<clean_dir>` | Exit 0; `CLAUDE.md`, `.claude/CLAUDE.md`, Core 7 skills present; obsolete skills absent |
    | SCN-010 / INSTALL_HOME_CLAUDE | `make install-home-claude` over `HOME` with existing `~/.claude/custom.txt` | Exit 0; 1 `.claude.backup.*` created with `custom.txt`; `~/.claude/` populated with Core 7 skills |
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


class ClaudeInstallContractTests(ContractTestCase):
    def test_install_claude_copies_required_contract_files(self) -> None:
        self.report_scenario(
            scenario_id="SCN-009-INSTALL-CLAUDE",
            command="make install-claude DEST=<dest>",
            packages=[
                ".claude/CLAUDE.md",
                ".claude/skills (Core 7)",
                "CLAUDE.md",
            ],
            given="Clean destination directory and Claude Code requirements",
            when="Executing 'make install-claude DEST=<dest>'",
            then="Target project receives root CLAUDE.md, .claude/CLAUDE.md, and Core 7 skills",
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            dest = Path(tmpdir) / "dest"
            dest.mkdir()
            proc = self.run_cmd("make", "install-claude", f"DEST={dest}")
            self.assertIn("Installation complete. Target project is now ready for Claude Code.", proc.stdout)

            claude_root = dest / ".claude"
            self.assertTrue((dest / "CLAUDE.md").exists())
            self.assertTrue((claude_root / "CLAUDE.md").exists())
            self.assertTrue((claude_root / "skills").exists())

            for skill in CORE_7_SKILLS:
                self.assertTrue(
                    (claude_root / "skills" / skill / "SKILL.md").exists(),
                    f"Core skill {skill} missing from .claude/skills/",
                )
            for skill in DELETED_SKILLS:
                self.assertFalse(
                    (claude_root / "skills" / skill).exists(),
                    f"Obsolete skill {skill} still present in .claude/skills/",
                )

            self.assert_contains(claude_root / "CLAUDE.md", "Core 7 Skills & State Machine")
            self.assert_contains(claude_root / "CLAUDE.md", "stateDiagram-v2")
            self.assert_contains(
                claude_root / "skills" / "test-first" / "SKILL.md",
                "Property-Based Testing",
            )
            self.assert_contains(
                claude_root / "skills" / "tracer-bullet" / "SKILL.md",
                "Lock the Observable Contract First",
            )

            self.observe(
                "SCN-009/INSTALL_CLAUDE_PROJECT",
                "make install-claude DEST=<clean_dir>",
                f"exit={proc.returncode}, CLAUDE.md+core_skills={len(CORE_7_SKILLS)}/7 present, obsolete_skills=0",
            )

    def test_install_home_claude_preserves_and_copies_expected_files(self) -> None:
        self.report_scenario(
            scenario_id="SCN-010-INSTALL-HOME-CLAUDE",
            command="make install-home-claude",
            packages=[
                ".claude/CLAUDE.md",
                ".claude/skills",
                ".claude.backup.*",
            ],
            given="Isolated user HOME environment with existing configurations",
            when="Executing 'make install-home-claude' with backup preservation",
            then="Backup is created and global ~/.claude contains CLAUDE.md and Core 7 skills",
        )
        with tempfile.TemporaryDirectory() as tmp_home:
            env = os.environ.copy()
            env["HOME"] = tmp_home

            existing_claude = Path(tmp_home) / ".claude"
            existing_claude.mkdir(parents=True)
            (existing_claude / "custom.txt").write_text("user note", encoding="utf-8")

            proc = self.run_cmd("make", "install-home-claude", env=env)
            self.assertIn("Home installation complete. Claude Code is now globally configured with Antigravity", proc.stdout)

            backups = list(Path(tmp_home).glob(".claude.backup.*"))
            self.assertEqual(len(backups), 1, "Claude backup directory was not created!")
            self.assertTrue((backups[0] / "custom.txt").exists())

            home_claude = Path(tmp_home) / ".claude"
            self.assertTrue((home_claude / "CLAUDE.md").exists())
            self.assertTrue((home_claude / "skills" / "investigation" / "SKILL.md").exists())
            self.assertTrue((home_claude / "skills" / "test-first" / "SKILL.md").exists())
            self.assertTrue((home_claude / "skills" / "dead-code-cleanup" / "SKILL.md").exists())
            self.assertFalse((home_claude / "skills" / "planner").exists())

            self.observe(
                "SCN-010/INSTALL_HOME_CLAUDE",
                "HOME=<existing_claude> make install-home-claude",
                f"exit={proc.returncode}, backups_created={len(backups)}, custom.txt backed up, ~/.claude populated",
            )


if __name__ == "__main__":
    unittest.main()
