#!/usr/bin/env python3
"""
Integration tests for Playbook Modes, Core Invariants, and Optional dagent Handshake.

Validates:
1. Standalone First guarantee: No hard dependency on dagent when .dagent/ is absent.
2. Presence and consistency of the 4 Playbook Modes across all target files:
   - README.md
   - .antigravity/ANTIGRAVITY.md
   - .antigravity/GEMINI.md
   - .codex/AGENTS.md
   - .agent/rules.md
3. Mermaid flowchart TD presence for Playbook Modes in key documents.
4. 4-column Drift Classification table (Classification, State, Action (通常環境), Action (dagent 連携環境)).
5. Optional Control Plane Integration (dagent) section and command contract.
6. Synchronization across architecture skills (.agent, .antigravity, .codex).
"""

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

TARGET_DOCS = [
    REPO_ROOT / "README.md",
    REPO_ROOT / ".antigravity" / "ANTIGRAVITY.md",
    REPO_ROOT / ".antigravity" / "GEMINI.md",
    REPO_ROOT / ".claude" / "CLAUDE.md",
    REPO_ROOT / ".codex" / "AGENTS.md",
    REPO_ROOT / ".agent" / "rules.md",
]

PLAYBOOK_MODES = [
    "Mode: InvestigationOnly",
    "Mode: TracerSpike",
    "Mode: TDD_Expand",
    "Mode: PreCommitCleanup",
]

ARCHITECTURE_SKILLS = [
    REPO_ROOT / ".agent" / "skills" / "architecture" / "SKILL.md",
    REPO_ROOT / ".antigravity" / "skills" / "architecture" / "SKILL.md",
    REPO_ROOT / ".claude" / "skills" / "architecture" / "SKILL.md",
    REPO_ROOT / ".codex" / "skills" / "architecture" / "SKILL.md",
]


class PlaybookAndDagentContractTests(unittest.TestCase):
    def test_target_docs_exist(self):
        """Ensure all required instruction and configuration files exist."""
        for doc in TARGET_DOCS:
            self.assertTrue(doc.is_file(), f"Missing required document: {doc}")

    def test_playbook_modes_defined_in_all_docs(self):
        """Verify that all 4 Playbook Modes are defined in each target document."""
        for doc in TARGET_DOCS:
            content = doc.read_text(encoding="utf-8")
            for mode in PLAYBOOK_MODES:
                self.assertIn(
                    mode,
                    content,
                    f"{doc.name} missing playbook mode: '{mode}'",
                )

    def test_mermaid_flowchart_in_docs(self):
        """Verify that the Core + Playbook flowchart TD diagram is embedded in target documents."""
        for doc in TARGET_DOCS:
            content = doc.read_text(encoding="utf-8")
            self.assertIn("```mermaid", content, f"{doc.name} missing mermaid block")
            self.assertIn("flowchart TD", content, f"{doc.name} missing flowchart TD")
            self.assertIn("ModeSelect", content, f"{doc.name} missing ModeSelect decision node")
            self.assertIn("InvestigationOnly", content, f"{doc.name} missing InvestigationOnly node")
            self.assertIn("TracerSpike", content, f"{doc.name} missing TracerSpike node")
            self.assertIn("TDD_Expand", content, f"{doc.name} missing TDD_Expand node")
            self.assertIn("PreCommitCleanup", content, f"{doc.name} missing PreCommitCleanup node")

    def test_drift_classification_table_schema(self):
        """Verify that all target docs use the 4-column Drift Classification table."""
        expected_headers = [
            "Classification",
            "State",
            "Action (通常環境)",
            "Action (dagent 連携環境)",
        ]
        for doc in TARGET_DOCS:
            content = doc.read_text(encoding="utf-8")
            for header in expected_headers:
                self.assertIn(
                    header,
                    content,
                    f"{doc.name} missing Drift Classification table column header: '{header}'",
                )
            # Check rows
            self.assertIn("NO_CHANGE", content)
            self.assertIn("MINOR_UPDATE", content)
            self.assertIn("STRUCTURAL_ADJUST", content)
            self.assertIn("proposal.yaml", content, f"{doc.name} missing proposal.yaml mention in STRUCTURAL_ADJUST")
            self.assertIn("dagent apply --actor=agent", content, f"{doc.name} missing dagent apply mention in STRUCTURAL_ADJUST")

    def test_optional_dagent_handshake_section(self):
        """Verify the Optional Control Plane Integration (dagent) section in each document."""
        for doc in TARGET_DOCS:
            content = doc.read_text(encoding="utf-8")
            self.assertIn(
                "Optional Control Plane Integration (dagent)",
                content,
                f"{doc.name} missing 'Optional Control Plane Integration (dagent)' section",
            )
            self.assertIn(
                "dagent start <task_id> --actor=agent",
                content,
                f"{doc.name} missing dagent start lifecycle command",
            )
            self.assertIn(
                "dagent done <task_id> --actor=agent",
                content,
                f"{doc.name} missing dagent done lifecycle command",
            )
            self.assertIn(
                "dagent block <task_id> --reason=\"...\" --actor=agent",
                content,
                f"{doc.name} missing dagent block lifecycle command",
            )
            self.assertIn(
                "dagent apply --actor=agent",
                content,
                f"{doc.name} missing dagent apply command",
            )
            # Standalone First guarantee clause
            self.assertIn(
                "完全なスタンドアロンとして動作します",
                content,
                f"{doc.name} missing standalone guarantee clause",
            )

    def test_architecture_skills_synchronized(self):
        """Verify that architecture skills in .agent, .antigravity, and .codex include dagent branches."""
        for skill_path in ARCHITECTURE_SKILLS:
            self.assertTrue(skill_path.is_file(), f"Missing skill file: {skill_path}")
            content = skill_path.read_text(encoding="utf-8")
            self.assertIn("NO_CHANGE", content)
            self.assertIn("MINOR_UPDATE", content)
            self.assertIn("STRUCTURAL_ADJUST", content)
            self.assertIn("proposal.yaml", content, f"{skill_path} missing proposal.yaml")
            self.assertIn("dagent apply --actor=agent", content, f"{skill_path} missing dagent apply")
            self.assertIn("通常環境", content, f"{skill_path} missing 通常環境 distinction")
            self.assertIn("dagent 連携環境", content, f"{skill_path} missing dagent 連携環境 distinction")

    def test_investigation_only_overhead_reduction(self):
        """Ensure InvestigationOnly mode specifies zero-code-change overhead reduction."""
        for doc in TARGET_DOCS:
            content = doc.read_text(encoding="utf-8")
            # Should mention fact gathering and skipping unnecessary tests/reviews
            self.assertTrue(
                "InvestigationOnly" in content and ("事実" in content or "fact" in content.lower()),
                f"{doc.name} does not adequately specify InvestigationOnly mode purpose",
            )

    def test_pragmatic_programmer_philosophy_in_docs(self):
        """Verify that Philosophical Foundations referencing The Pragmatic Programmer exist in all docs."""
        for doc in TARGET_DOCS:
            content = doc.read_text(encoding="utf-8")
            self.assertIn(
                "The Pragmatic Programmer",
                content,
                f"{doc.name} missing 'The Pragmatic Programmer' reference",
            )
            self.assertIn(
                "Unix哲学",
                content,
                f"{doc.name} missing 'Unix哲学' reference",
            )
            self.assertIn(
                "Tracer Bullets",
                content,
                f"{doc.name} missing 'Tracer Bullets' reference",
            )
            self.assertIn(
                "Design by Contract",
                content,
                f"{doc.name} missing 'Design by Contract' reference",
            )

    def test_stream_separation_and_human_reproducibility_in_tracer_skills(self):
        """Verify stream separation (stdout/stderr/stdin) and human reproducibility one-liners in tracer-bullet skills."""
        tracer_skills = [
            REPO_ROOT / ".agent" / "skills" / "tracer-bullet" / "SKILL.md",
            REPO_ROOT / ".antigravity" / "skills" / "tracer-bullet" / "SKILL.md",
            REPO_ROOT / ".claude" / "skills" / "tracer-bullet" / "SKILL.md",
            REPO_ROOT / ".codex" / "skills" / "tracer-bullet" / "SKILL.md",
        ]
        for skill_path in tracer_skills:
            self.assertTrue(skill_path.is_file(), f"Missing skill file: {skill_path}")
            content = skill_path.read_text(encoding="utf-8")
            self.assertIn("The Pragmatic Programmer", content, f"{skill_path} missing Pragmatic Programmer")
            self.assertIn("stdout", content, f"{skill_path} missing stdout stream rule")
            self.assertIn("stderr", content, f"{skill_path} missing stderr stream rule")
            self.assertIn("stdin", content, f"{skill_path} missing stdin stream rule")
            self.assertIn("Human Reproducibility", content, f"{skill_path} missing Human Reproducibility")
            self.assertIn("one-liner", content.lower(), f"{skill_path} missing shell one-liner requirement")

    def test_gwt_and_package_visibility_in_test_first_skills(self):
        """Verify GWT dual-layer clarity and Encompassed Packages Summary in test-first skills."""
        test_first_skills = [
            REPO_ROOT / ".agent" / "skills" / "test-first" / "SKILL.md",
            REPO_ROOT / ".antigravity" / "skills" / "test-first" / "SKILL.md",
            REPO_ROOT / ".claude" / "skills" / "test-first" / "SKILL.md",
            REPO_ROOT / ".codex" / "skills" / "test-first" / "SKILL.md",
        ]
        for skill_path in test_first_skills:
            self.assertTrue(skill_path.is_file(), f"Missing skill file: {skill_path}")
            content = skill_path.read_text(encoding="utf-8")
            self.assertIn("Given / When / Then (GWT) Format & Package Visibility", content, f"{skill_path} missing GWT section title")
            self.assertIn("Dual-Layer GWT Clarity", content, f"{skill_path} missing Dual-Layer GWT Clarity")
            self.assertIn("=== CLI Contract Execution ===", content, f"{skill_path} missing CLI Contract Execution banner")
            self.assertIn("=== CLI Contract: Encompassed Packages Summary ===", content, f"{skill_path} missing Encompassed Packages Summary banner")
            self.assertIn("[Scenario]:", content, f"{skill_path} missing [Scenario]: field")
            self.assertIn("[Encompassed Packages]:", content, f"{skill_path} missing [Encompassed Packages]: field")
            self.assertIn("[GWT Scenario]:", content, f"{skill_path} missing [GWT Scenario]: block")
            self.assertIn("tearDownClass", content, f"{skill_path} missing Python pattern snippet")
            self.assertIn("TestMain", content, f"{skill_path} missing Go pattern snippet")


if __name__ == "__main__":
    unittest.main()

