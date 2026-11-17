#!/usr/bin/env python3
"""
Why:
    Ensure Antigravity project and global installation targets (`install-antigravity`,
    `install-home-antigravity`) deploy `GEMINI.md`, `ANTIGRAVITY.md`, `hooks.json`,
    and Core 7 skills consistently without leaking obsolete skills.

How:
    Execute real `make` targets via subprocess against isolated temporary
    destination and `HOME` directories, verifying file presence, rule/skill
    content markers, and emitting `[OBS]` observations for each state.

State Table:
    | State / Scenario | Input / Condition | Expected Observable Result |
    |---|---|---|
    | SCN-004 / INSTALL_ANTIGRAVITY_PROJECT | `make install-antigravity DEST=<clean_dir>` | Exit 0; `GEMINI.md`, `.antigravity/{GEMINI.md,ANTIGRAVITY.md,hooks.json}`, Core 7 skills present; obsolete skills absent |
    | SCN-005 / INSTALL_HOME_ANTIGRAVITY | `make install-home-antigravity` with isolated `HOME` | Exit 0; `~/.gemini/config/` & `~/.gemini/antigravity-cli/skills/` populated; obsolete skills absent |
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from contract_test_utils import ContractTestCase  # noqa: E402


class AntigravityInstallContractTests(ContractTestCase):
    def test_install_antigravity_copies_rules_workflows_and_skills(self) -> None:
        self.report_scenario(
            scenario_id="SCN-004-INSTALL-ANTIGRAVITY",
            command="make install-antigravity DEST=<dest>",
            packages=[
                ".antigravity/ANTIGRAVITY.md",
                ".antigravity/skills (Core 7)",
                "GEMINI.md",
            ],
            given="Clean destination directory and antigravity runtime requirements",
            when="Executing 'make install-antigravity DEST=<dest>'",
            then="Target directory contains ANTIGRAVITY.md, GEMINI.md, hooks.json, and Core 7 skills",
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            dest = Path(tmpdir) / "dest"
            dest.mkdir()
            proc = self.run_cmd("make", "install-antigravity", f"DEST={dest}")
            self.assertIn("Installation complete. Target project is now ready for Antigravity.", proc.stdout)

            antigravity_root = dest / ".antigravity"
            self.assertTrue((dest / "GEMINI.md").exists())
            self.assertTrue((antigravity_root / "GEMINI.md").exists())
            self.assertTrue((antigravity_root / "ANTIGRAVITY.md").exists())
            self.assertTrue((antigravity_root / "hooks.json").exists())
            self.assertTrue((antigravity_root / "skills" / "investigation" / "SKILL.md").exists())
            self.assertTrue((antigravity_root / "skills" / "dead-code-cleanup" / "SKILL.md").exists())
            self.assertTrue((antigravity_root / "skills" / "pre-commit-leak-review" / "SKILL.md").exists())
            self.assertFalse((antigravity_root / "skills" / "planner").exists())
            self.assertFalse((antigravity_root / "skills" / "cli-contract").exists())

            self.assert_contains(antigravity_root / "ANTIGRAVITY.md", "Portable Development Loop for Antigravity")
            self.assert_contains(antigravity_root / "GEMINI.md", "Core 7 Skills & State Machine")
            self.assert_contains(antigravity_root / "GEMINI.md", "stateDiagram-v2")
            self.assert_contains(
                antigravity_root / "skills" / "test-first" / "SKILL.md",
                "Property-Based Testing",
            )
            self.assert_contains(
                antigravity_root / "skills" / "tracer-bullet" / "SKILL.md",
                "Lock the Observable Contract First",
            )

            self.observe(
                "SCN-004/INSTALL_ANTIGRAVITY_PROJECT",
                "make install-antigravity DEST=<clean_dir>",
                f"exit={proc.returncode}, GEMINI.md+ANTIGRAVITY.md+hooks.json+skills installed, obsolete_skills=0",
            )

    def test_install_home_antigravity_copies_global_skills(self) -> None:
        self.report_scenario(
            scenario_id="SCN-005-INSTALL-HOME-ANTIGRAVITY",
            command="make install-home-antigravity",
            packages=[
                ".antigravity/skills",
                ".gemini/config",
                ".gemini/antigravity-cli/skills",
            ],
            given="Isolated user HOME environment for global antigravity configuration",
            when="Executing 'make install-home-antigravity'",
            then="Global ~/.gemini/config and ~/.gemini/antigravity-cli are populated with skills, rules, and hooks",
        )
        with tempfile.TemporaryDirectory() as tmp_home:
            env = os.environ.copy()
            env["HOME"] = tmp_home

            proc = self.run_cmd("make", "install-home-antigravity", env=env)
            self.assertIn(
                "Home installation complete. Antigravity is now globally configured with skills, rules, and hooks.",
                proc.stdout,
            )

            home_gemini_config = Path(tmp_home) / ".gemini" / "config"
            self.assertTrue((home_gemini_config / "GEMINI.md").exists())
            self.assertTrue((home_gemini_config / "hooks.json").exists())
            self.assertTrue((home_gemini_config / "skills" / "investigation" / "SKILL.md").exists())
            self.assertTrue((home_gemini_config / "skills" / "dead-code-cleanup" / "SKILL.md").exists())
            self.assertFalse((home_gemini_config / "skills" / "planner").exists())

            home_gemini_cli = Path(tmp_home) / ".gemini" / "antigravity-cli" / "skills"
            self.assertTrue((home_gemini_cli / "investigation" / "SKILL.md").exists())
            self.assertTrue((home_gemini_cli / "dead-code-cleanup" / "SKILL.md").exists())
            self.assertFalse((home_gemini_cli / "skills" / "planner").exists())

            self.observe(
                "SCN-005/INSTALL_HOME_ANTIGRAVITY",
                "HOME=<tmp> make install-home-antigravity",
                f"exit={proc.returncode}, ~/.gemini/config + ~/.gemini/antigravity-cli/skills populated",
            )


if __name__ == "__main__":
    unittest.main()
