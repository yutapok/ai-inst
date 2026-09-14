import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Dict, Optional



REPO_ROOT = Path(__file__).resolve().parents[2]


class CodexContractIntegrationTests(unittest.TestCase):
    maxDiff = None
    _encompassed_packages: set = set()

    @classmethod
    def tearDownClass(cls) -> None:
        super().tearDownClass()
        if cls._encompassed_packages:
            print("\n=== CLI Contract: Encompassed Packages Summary ===")
            for pkg in sorted(cls._encompassed_packages):
                print(f"  - {pkg}")
            print("===================================================\n")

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
            self._encompassed_packages.add(pkg)
        pkgs_str = ", ".join(packages)
        print(f"\n=== CLI Contract Execution ===")
        print(f"[Scenario]: {scenario_id}")
        print(f"[Command]: {command}")
        print(f"[Encompassed Packages]: {pkgs_str}")
        print(f"[GWT Scenario]:")
        print(f"  Given: {given}")
        print(f"  When:  {when}")
        print(f"  Then:  {then}")

    def run_cmd(self, *args: str, env: Optional[Dict[str, str]] = None):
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
        content = path.read_text()
        self.assertIn(expected, content, f"{path} did not contain expected text: {expected}")

    def test_make_help_advertises_codex_targets(self) -> None:
        # 1. Given: Makefile defines project targets and installation hooks
        self.report_scenario(
            scenario_id="SCN-001-MAKE-HELP",
            command="make help",
            packages=["Makefile"],
            given="Makefile defines project targets and installation hooks",
            when="Running 'make help' in repository root",
            then="Standard installation targets for codex and antigravity are advertised",
        )
        # 2. When: Running 'make help'
        proc = self.run_cmd("make", "help")
        # 3. Then: Advertised targets include codex and antigravity installers
        self.assertIn("make install-codex", proc.stdout)
        self.assertIn("make install-home-codex-core", proc.stdout)
        self.assertIn("make install-home-codex", proc.stdout)
        self.assertIn("make install-home-codex-minimal", proc.stdout)
        self.assertIn("make install-antigravity", proc.stdout)
        self.assertIn("make install-home-antigravity", proc.stdout)
        self.assertIn("make install-claude", proc.stdout)
        self.assertIn("make install-home-claude", proc.stdout)

    def test_install_codex_copies_required_contract_files(self) -> None:
        # 1. Given: Clean destination directory and fresh installation target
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
            # 2. When: Executing 'make install-codex'
            proc = self.run_cmd("make", "install-codex", f"DEST={dest}")
            # 3. Then: Installation succeeds and verified contracts exist
            self.assertIn("Installation complete. Target project is now ready for Codex.", proc.stdout)

            codex_root = dest / ".codex"
            self.assertTrue((codex_root / "AGENTS.md").exists())
            self.assertTrue((codex_root / "config.toml").exists())
            self.assertTrue((codex_root / "report-contract" / "README.md").exists())
            self.assertTrue((codex_root / "reports").exists())
            self.assertTrue((codex_root / "agents" / "architect.toml").exists())
            self.assertTrue((codex_root / "agents" / "tracer.toml").exists())

            # Core 7 skills must exist
            core_7_skills = [
                "investigation",
                "tracer-bullet",
                "test-first",
                "review",
                "architecture",
                "dead-code-cleanup",
                "pre-commit-leak-review",
            ]
            for skill in core_7_skills:
                self.assertTrue(
                    (codex_root / "skills" / skill / "SKILL.md").exists(),
                    f"Core skill {skill} missing from .codex/skills/",
                )

            # Deleted skills must NOT exist
            deleted_skills = ["cli-contract", "planner", "report-observability"]
            for skill in deleted_skills:
                self.assertFalse(
                    (codex_root / "skills" / skill).exists(),
                    f"Obsolete skill {skill} still present in .codex/skills/",
                )

            # State machine graph and rules in AGENTS.md
            self.assert_contains(codex_root / "AGENTS.md", "Core 7 Skills & State Machine")
            self.assert_contains(codex_root / "AGENTS.md", "stateDiagram-v2")
            self.assert_contains(codex_root / "AGENTS.md", "次のステップ:")

            # Integrated contract rules in tracer-bullet and test-first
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

    def test_install_home_codex_variants_copy_expected_files(self) -> None:
        # 1. Given: Isolated user HOME directory with optional stale legacy configurations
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

            # 2. When: Running install-home-codex-core
            proc = self.run_cmd("make", "install-home-codex-core", env=env)
            # 3. Then: Core files are installed without extras
            self.assertIn("Core home installation complete. Codex is now globally configured", proc.stdout)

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

        with tempfile.TemporaryDirectory() as tmp_home:
            env = os.environ.copy()
            env["HOME"] = tmp_home

            stale = Path(tmp_home) / ".codex"
            (stale / "agents").mkdir(parents=True)
            (stale / "agents" / "obsolete.txt").write_text("old")
            # 2. When: Running full install-home-codex with stale files
            proc = self.run_cmd("make", "install-home-codex", env=env)
            # 3. Then: Stale files are purged and full codex suite is installed
            self.assertIn("Home installation complete. Codex is now globally configured", proc.stdout)

            home_codex = Path(tmp_home) / ".codex"
            self.assertTrue((home_codex / "AGENTS.md").exists())
            self.assertTrue((home_codex / "config.toml").exists())
            self.assertTrue((home_codex / "skills" / "test-first" / "SKILL.md").exists())
            self.assertTrue((home_codex / "skills" / "dead-code-cleanup" / "SKILL.md").exists())
            self.assertTrue((home_codex / "report-contract" / "run-log.sample.jsonl").exists())
            self.assertTrue((home_codex / "reports").exists())
            self.assertTrue((home_codex / "agents" / "tester.toml").exists())
            self.assertFalse((home_codex / "agents" / "obsolete.txt").exists())

    def test_install_antigravity_copies_rules_workflows_and_skills(self) -> None:
        # 1. Given: Clean destination directory and antigravity runtime requirements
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
            # 2. When: Running 'make install-antigravity'
            proc = self.run_cmd("make", "install-antigravity", f"DEST={dest}")
            # 3. Then: Antigravity rules and Core 7 skills are installed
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

    def test_install_home_antigravity_copies_global_skills(self) -> None:
        # 1. Given: Isolated user HOME environment for global antigravity configuration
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

            # 2. When: Running 'make install-home-antigravity'
            proc = self.run_cmd("make", "install-home-antigravity", env=env)
            # 3. Then: Global config directories receive rules and skills
            self.assertIn("Home installation complete. Antigravity is now globally configured with skills, rules, and hooks.", proc.stdout)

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

    def test_cli_linter_detects_breaking_drift(self) -> None:
        # 1. Given: Baseline CLI specification vs breaking and compatible modifications
        self.report_scenario(
            scenario_id="SCN-006-CLI-LINTER-DRIFT",
            command="python3 tools/cli_linter/lint_cli.py --baseline <base> --current <curr>",
            packages=["tools/cli_linter/lint_cli.py"],
            given="Baseline CLI specification vs breaking and compatible modifications",
            when="Running tools/cli_linter/lint_cli.py across breaking and non-breaking variations",
            then="Breaking drift exits with code 1 with explicit flag/schema messages; compatible extension exits with code 0",
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            base_file = Path(tmpdir) / "baseline.json"
            curr_broken = Path(tmpdir) / "broken.json"
            curr_compat = Path(tmpdir) / "compat.json"

            base_file.write_text(
                '{"name": "mycli", "flags": {"--env": {"required": false, "default": "dev"}}, "subcommands": {"deploy": {"flags": {"--force": {"required": false}}}}}'
            )
            # Breaking: removed --env flag
            curr_broken.write_text(
                '{"name": "mycli", "flags": {}, "subcommands": {"deploy": {"flags": {"--force": {"required": false}}}}}'
            )
            # Compatible: added optional --dry-run
            curr_compat.write_text(
                '{"name": "mycli", "flags": {"--env": {"required": false, "default": "dev"}, "--dry-run": {"required": false}}, "subcommands": {"deploy": {"flags": {"--force": {"required": false}}}}}'
            )

            # 2. When: Running linter on broken contract
            proc_fail = subprocess.run(
                ["python3", "tools/cli_linter/lint_cli.py", "--baseline", str(base_file), "--current", str(curr_broken)],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            # 3. Then: Fails with exit code 1 and specifies missing flag
            self.assertEqual(proc_fail.returncode, 1)
            self.assertIn("Flag removed: '--env'", proc_fail.stdout)

            # 2. When: Running linter on compatible extension
            proc_pass = subprocess.run(
                ["python3", "tools/cli_linter/lint_cli.py", "--baseline", str(base_file), "--current", str(curr_compat)],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            # 3. Then: Passes with exit code 0
            self.assertEqual(proc_pass.returncode, 0)
            self.assertIn("New optional flag added: '--dry-run' (Compatible)", proc_pass.stdout)

            # Test recursive nested subcommands and output_schema breaking detection
            base_nested = Path(tmpdir) / "base_nested.json"
            curr_nested_broken = Path(tmpdir) / "curr_nested_broken.json"

            base_nested.write_text(json.dumps({
                "name": "mycli",
                "subcommands": {
                    "cluster": {
                        "subcommands": {
                            "node": {
                                "flags": {"--zone": {"required": True}},
                                "output_schema": {
                                    "type": "object",
                                    "properties": {
                                        "id": {"type": "string"},
                                        "status": {"type": "string"}
                                    }
                                }
                            }
                        }
                    }
                }
            }))

            curr_nested_broken.write_text(json.dumps({
                "name": "mycli",
                "subcommands": {
                    "cluster": {
                        "subcommands": {
                            "node": {
                                "flags": {},
                                "output_schema": {
                                    "type": "object",
                                    "properties": {
                                        "id": {"type": "number"}
                                    }
                                }
                            }
                        }
                    }
                }
            }))

            # 2. When: Running linter on nested broken schema
            proc_nested = subprocess.run(
                ["python3", "tools/cli_linter/lint_cli.py", "--baseline", str(base_nested), "--current", str(curr_nested_broken)],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            # 3. Then: Fails and pinpoints removed property and type mutation
            self.assertEqual(proc_nested.returncode, 1)
            self.assertIn("[cluster node] Flag removed: '--zone'", proc_nested.stdout)
            self.assertIn("[cluster node] output_schema property removed: 'status'", proc_nested.stdout)
            self.assertIn("[cluster node] output_schema property 'id' type changed from 'string' to 'number'", proc_nested.stdout)

    def test_install_home_codex_preserves_reports_and_creates_backup(self) -> None:
        # 1. Given: Pre-existing ~/.codex directory containing historical reports and configurations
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

            # Create existing .codex with critical report and config
            existing_codex = Path(tmp_home) / ".codex"
            reports_dir = existing_codex / "reports"
            reports_dir.mkdir(parents=True)
            report_file = reports_dir / "session_log_001.jsonl"
            report_file.write_text('{"event": "task_completed"}')

            # 2. When: Run make install-home-codex-core
            proc = self.run_cmd("make", "install-home-codex-core", env=env)
            # 3. Then: Backup created and reports preserved
            self.assertEqual(proc.returncode, 0)
            self.assertIn("Backing up existing", proc.stdout)

            # Verify backup directory was created
            backups = list(Path(tmp_home).glob(".codex.backup.*"))
            self.assertEqual(len(backups), 1, "Backup directory was not created!")
            self.assertTrue((backups[0] / "reports" / "session_log_001.jsonl").exists())

            # Verify original reports were preserved (NOT deleted)
            self.assertTrue(report_file.exists(), "Existing reports were deleted!")
            self.assertEqual(report_file.read_text(), '{"event": "task_completed"}')

    def test_report_contract_schema_and_evidence_graph(self) -> None:
        """Verify report contract 2.0.0 schema, capability tiers, and verification levels."""
        # 1. Given: Report contract specification 2.0.0 sample files and README
        self.report_scenario(
            scenario_id="SCN-008-REPORT-CONTRACT-SCHEMA",
            command="verify .codex/report-contract schema 2.0.0 and samples",
            packages=[
                ".codex/report-contract",
            ],
            given="Report contract specification 2.0.0 sample files and README",
            when="Validating schema version, capability tiers, and evidence verification levels",
            then="Samples adhere to schema 2.0.0, valid capability tiers, valid evidence levels, and shareability guidelines",
        )
        contract_dir = REPO_ROOT / ".codex" / "report-contract"

        # 2. When: Reading and parsing run-log.sample.jsonl
        run_log_sample = contract_dir / "run-log.sample.jsonl"
        self.assertTrue(run_log_sample.is_file())
        with open(run_log_sample, "r", encoding="utf-8") as fp:
            line = fp.readline()
            data = json.loads(line)

        # 3. Then: Schema and capability tiers strictly comply
        self.assertEqual(data.get("schema_version"), "2.0.0")
        facts = data.get("facts", {})
        self.assertIn(facts.get("capability_tier"), {"routine", "standard", "frontier"})
        evidence_list = facts.get("evidence", [])
        self.assertIsInstance(evidence_list, list)
        self.assertGreaterEqual(len(evidence_list), 1)

        valid_levels = {"LOCAL_STATIC", "LOCAL_RUNTIME", "REMOTE_RUNTIME", "PRODUCTION"}
        for ev in evidence_list:
            self.assertIn("claim", ev)
            self.assertIn("command", ev)
            self.assertIn("status", ev)
            self.assertIn(ev.get("level"), valid_levels)

        # Verify verification-ledger.sample.jsonl
        ledger_sample = contract_dir / "verification-ledger.sample.jsonl"
        with open(ledger_sample, "r", encoding="utf-8") as fp:
            ledger_data = json.loads(fp.readline())
        self.assertIn(ledger_data.get("facts", {}).get("verification_level"), valid_levels)

        # Verify README Shareability Guidelines
        readme = contract_dir / "README.md"
        content = readme.read_text(encoding="utf-8")
        self.assertIn("Shareability Guidelines", content)
        self.assertIn("Strip Private Information", content)

    def test_install_claude_copies_required_contract_files(self) -> None:
        # 1. Given: Clean destination directory and Claude Code requirements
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
            # 2. When: Running 'make install-claude'
            proc = self.run_cmd("make", "install-claude", f"DEST={dest}")
            # 3. Then: Installation succeeds and verified contracts exist
            self.assertIn("Installation complete. Target project is now ready for Claude Code.", proc.stdout)

            claude_root = dest / ".claude"
            self.assertTrue((dest / "CLAUDE.md").exists())
            self.assertTrue((claude_root / "CLAUDE.md").exists())
            self.assertTrue((claude_root / "skills").exists())

            core_7_skills = [
                "investigation",
                "tracer-bullet",
                "test-first",
                "review",
                "architecture",
                "dead-code-cleanup",
                "pre-commit-leak-review",
            ]
            for skill in core_7_skills:
                self.assertTrue(
                    (claude_root / "skills" / skill / "SKILL.md").exists(),
                    f"Core skill {skill} missing from .claude/skills/",
                )

            deleted_skills = ["cli-contract", "planner", "report-observability"]
            for skill in deleted_skills:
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

    def test_install_home_claude_preserves_and_copies_expected_files(self) -> None:
        # 1. Given: Isolated user HOME environment with existing configurations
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

            # Pre-existing .claude with custom file
            existing_claude = Path(tmp_home) / ".claude"
            existing_claude.mkdir(parents=True)
            (existing_claude / "custom.txt").write_text("user note")

            # 2. When: Executing 'make install-home-claude'
            proc = self.run_cmd("make", "install-home-claude", env=env)
            # 3. Then: Backup created and files copied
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


if __name__ == "__main__":
    unittest.main()



