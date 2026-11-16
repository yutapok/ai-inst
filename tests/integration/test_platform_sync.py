#!/usr/bin/env python3
"""Integration & Contract Tests for the 4-Platform Single-Source Sync Lever."""

import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SYNC_SCRIPT = REPO_ROOT / "tools" / "sync" / "sync_platforms.py"


class PlatformSyncTests(unittest.TestCase):
    def _run_sync(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(SYNC_SCRIPT), *args],
            cwd=REPO_ROOT,
            text=True,
            capture_output=True,
            check=False,
        )

    def _copy_sync_sandbox(self, tmp_root: Path) -> None:
        """Create an isolated copy of sources/ and the 4 platform directories."""
        shutil.copytree(REPO_ROOT / "sources", tmp_root / "sources")
        for pdir in (".agent", ".antigravity", ".claude", ".codex"):
            shutil.copytree(REPO_ROOT / pdir, tmp_root / pdir)

    def test_repo_is_in_sync(self) -> None:
        """Verify live repository passes sync_platforms.py --check with Exit Code 0."""
        proc = self._run_sync("--check")
        self.assertEqual(
            proc.returncode,
            0,
            f"Expected --check to exit 0.\nstdout:\n{proc.stdout}\nstderr:\n{proc.stderr}",
        )
        self.assertIn("OK: 33/33 platform files are in sync.", proc.stdout)

    def test_detects_content_drift_and_repairs(self) -> None:
        """Verify --check exits 1 on drifted rule/skill files and sync repairs them to 0."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_root = Path(tmpdir)
            self._copy_sync_sandbox(tmp_root)

            # Introduce drift in a rule file and a Core 7 skill file
            drifted_rule = tmp_root / ".claude" / "CLAUDE.md"
            drifted_rule.write_text(
                drifted_rule.read_text(encoding="utf-8") + "\n# manual drift\n",
                encoding="utf-8",
            )
            drifted_skill = tmp_root / ".codex" / "skills" / "tracer-bullet" / "SKILL.md"
            drifted_skill.write_text("# drifted skill\n", encoding="utf-8")

            check_fail = self._run_sync("--check", "--root", str(tmp_root))
            self.assertEqual(check_fail.returncode, 1)
            self.assertIn("DRIFT: .claude/CLAUDE.md (out of sync)", check_fail.stderr)
            self.assertIn(
                "DRIFT: .codex/skills/tracer-bullet/SKILL.md (out of sync)",
                check_fail.stderr,
            )

            # Run sync to repair
            sync_proc = self._run_sync("--root", str(tmp_root))
            self.assertEqual(sync_proc.returncode, 0, sync_proc.stderr)
            self.assertIn("UPDATED: .claude/CLAUDE.md", sync_proc.stdout)
            self.assertIn("UPDATED: .codex/skills/tracer-bullet/SKILL.md", sync_proc.stdout)

            # Re-check must exit 0
            check_ok = self._run_sync("--check", "--root", str(tmp_root))
            self.assertEqual(check_ok.returncode, 0, check_ok.stderr)

    def test_detects_missing_file_and_repairs(self) -> None:
        """Verify --check exits 1 when a generated platform file is missing."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_root = Path(tmpdir)
            self._copy_sync_sandbox(tmp_root)

            missing_file = tmp_root / ".antigravity" / "skills" / "review" / "SKILL.md"
            missing_file.unlink()

            check_fail = self._run_sync("--check", "--no-diff", "--root", str(tmp_root))
            self.assertEqual(check_fail.returncode, 1)
            self.assertIn(
                "DRIFT: .antigravity/skills/review/SKILL.md (missing)",
                check_fail.stderr,
            )

            sync_proc = self._run_sync("--root", str(tmp_root))
            self.assertEqual(sync_proc.returncode, 0, sync_proc.stderr)
            self.assertTrue(missing_file.is_file())

            check_ok = self._run_sync("--check", "--root", str(tmp_root))
            self.assertEqual(check_ok.returncode, 0, check_ok.stderr)

    def test_single_source_change_propagates_to_all_platforms(self) -> None:
        """Verify editing one shared section in sources/ triggers drift on all 5 rule files and sync updates all."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_root = Path(tmpdir)
            self._copy_sync_sandbox(tmp_root)

            shared_sec = tmp_root / "sources" / "rules" / "sections" / "core_principles.md"
            shared_sec.write_text(
                shared_sec.read_text(encoding="utf-8") + "\n5. **Single-Source Sync Marker**\n",
                encoding="utf-8",
            )

            check_fail = self._run_sync("--check", "--no-diff", "--root", str(tmp_root))
            self.assertEqual(check_fail.returncode, 1)
            for rel in (
                ".agent/rules.md",
                ".antigravity/ANTIGRAVITY.md",
                ".antigravity/GEMINI.md",
                ".claude/CLAUDE.md",
                ".codex/AGENTS.md",
            ):
                self.assertIn(f"DRIFT: {rel} (out of sync)", check_fail.stderr)

            sync_proc = self._run_sync("--root", str(tmp_root))
            self.assertEqual(sync_proc.returncode, 0, sync_proc.stderr)

            for rel in (
                ".agent/rules.md",
                ".antigravity/ANTIGRAVITY.md",
                ".antigravity/GEMINI.md",
                ".claude/CLAUDE.md",
                ".codex/AGENTS.md",
            ):
                self.assertIn(
                    "Single-Source Sync Marker",
                    (tmp_root / rel).read_text(encoding="utf-8"),
                )

            check_ok = self._run_sync("--check", "--root", str(tmp_root))
            self.assertEqual(check_ok.returncode, 0, check_ok.stderr)

    def test_generated_files_have_no_obsolete_skill_references(self) -> None:
        """Ensure generated rules and Core 7 skills contain no obsolete cli-contract or planner skill refs."""
        obsolete_pattern = re.compile(r"\bcli-contract\b|\bplanner\b(?!-checkpoints\.jsonl)")
        targets = [
            REPO_ROOT / ".agent" / "rules.md",
            REPO_ROOT / ".antigravity" / "ANTIGRAVITY.md",
            REPO_ROOT / ".antigravity" / "GEMINI.md",
            REPO_ROOT / ".claude" / "CLAUDE.md",
            REPO_ROOT / ".codex" / "AGENTS.md",
        ]
        for pdir in (".agent", ".antigravity", ".claude", ".codex"):
            for skill in (
                "architecture",
                "dead-code-cleanup",
                "investigation",
                "pre-commit-leak-review",
                "review",
                "test-first",
                "tracer-bullet",
            ):
                targets.append(REPO_ROOT / pdir / "skills" / skill / "SKILL.md")

        for path in targets:
            content = path.read_text(encoding="utf-8")
            match = obsolete_pattern.search(content)
            self.assertIsNone(
                match,
                f"Obsolete skill reference '{match.group(0) if match else ''}' found in {path}",
            )


if __name__ == "__main__":
    unittest.main()
