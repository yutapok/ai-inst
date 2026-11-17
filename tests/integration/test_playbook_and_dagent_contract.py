#!/usr/bin/env python3
"""
Why:
    Ensure all 6 instruction/rule documents (`README.md`, `.antigravity/`,
    `.claude/`, `.codex/`, `.agent/`) and Core skill files preserve Playbook
    Modes, Standalone-First dagent handshake semantics, Drift Classification
    schema, Pragmatic Programmer / Unix philosophy, stream separation, and GWT
    contract visibility.

How:
    Read each target document and skill file from disk, assert required
    sections, Mermaid flowcharts, 4-column tables, and CLI/GWT markers, and emit
    `[OBS]` observations summarizing the verified document/skill counts.

State Table:
    | State / Scenario | Input / Condition | Expected Observable Result |
    |---|---|---|
    | PLAYBOOK / TARGET_DOCS_EXIST | 6 target docs (`README.md` + 5 platform rule files) | All 6 files exist on disk |
    | PLAYBOOK / MODES_DEFINED | Scan 6 target docs for 4 Playbook Modes | All 4 modes (`InvestigationOnly`, `TracerSpike`, `TDD_Expand`, `PreCommitCleanup`) in all 6 docs |
    | PLAYBOOK / MERMAID_FLOWCHART | Scan 6 target docs for `flowchart TD` & mode nodes | All 6 docs contain Mermaid `flowchart TD` with all 5 nodes |
    | PLAYBOOK / DRIFT_TABLE_SCHEMA | Scan 6 target docs for 4-column Drift table | All 6 docs have 4 headers + `NO_CHANGE`/`MINOR_UPDATE`/`STRUCTURAL_ADJUST` |
    | PLAYBOOK / DAGENT_HANDSHAKE | Scan 6 target docs for `Optional Control Plane Integration (dagent)` | All 6 docs define `start`/`done`/`block`/`apply` + standalone clause |
    | PLAYBOOK / ARCHITECTURE_SKILLS | 4 platform `architecture/SKILL.md` files | All 4 include Drift branches + `通常環境`/`dagent 連携環境` |
    | PLAYBOOK / INVESTIGATION_ONLY | Scan 6 target docs for `InvestigationOnly` fact-gathering rule | All 6 docs specify zero-code-change fact gathering |
    | PLAYBOOK / PHILOSOPHY | Scan 6 target docs for Pragmatic Programmer & Unix references | All 6 docs reference Pragmatic Programmer, Unix哲学, Tracer Bullets, Design by Contract |
    | PLAYBOOK / TRACER_STREAMS | 4 platform `tracer-bullet/SKILL.md` files | All 4 specify `stdout`/`stderr`/`stdin` + Human Reproducibility one-liner |
    | PLAYBOOK / TEST_FIRST_GWT | 4 platform `test-first/SKILL.md` files | All 4 specify Dual-Layer GWT Clarity, CLI Contract Execution & Encompassed Packages banners |
    | PLAYBOOK / UX_PROBLEM_FRAMING | 4 platform `investigation/SKILL.md`, 4 `review/SKILL.md`, 6 target docs | Intent/structure checks: Problem Frame (Who/Outcome/Non-Goals), Goal Drift Check, Stage 1 TaskStart gate & Lightweight Bypass |
"""

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from contract_test_utils import log_observation  # noqa: E402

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
        log_observation(
            "PLAYBOOK/TARGET_DOCS_EXIST",
            f"check {len(TARGET_DOCS)} target rule/README files",
            f"existing={len(TARGET_DOCS)}/{len(TARGET_DOCS)}",
        )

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
        log_observation(
            "PLAYBOOK/MODES_DEFINED",
            f"scan {len(TARGET_DOCS)} docs for {len(PLAYBOOK_MODES)} Playbook Modes",
            f"verified={len(TARGET_DOCS)}/{len(TARGET_DOCS)} docs x {len(PLAYBOOK_MODES)} modes",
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
        log_observation(
            "PLAYBOOK/MERMAID_FLOWCHART",
            f"verify flowchart TD + 5 mode nodes in {len(TARGET_DOCS)} docs",
            f"verified={len(TARGET_DOCS)}/{len(TARGET_DOCS)} docs",
        )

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
        log_observation(
            "PLAYBOOK/DRIFT_TABLE_SCHEMA",
            f"verify 4-column Drift table & 3 classifications in {len(TARGET_DOCS)} docs",
            f"verified={len(TARGET_DOCS)}/{len(TARGET_DOCS)} docs",
        )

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
        log_observation(
            "PLAYBOOK/DAGENT_HANDSHAKE",
            f"verify Optional Control Plane Integration (dagent) in {len(TARGET_DOCS)} docs",
            f"verified={len(TARGET_DOCS)}/{len(TARGET_DOCS)} docs (standalone clause + 4 CLI verbs)",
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
        log_observation(
            "PLAYBOOK/ARCHITECTURE_SKILLS",
            f"verify Drift & dagent branches in {len(ARCHITECTURE_SKILLS)} architecture skills",
            f"verified={len(ARCHITECTURE_SKILLS)}/{len(ARCHITECTURE_SKILLS)} platforms",
        )

    def test_investigation_only_overhead_reduction(self):
        """Ensure InvestigationOnly mode specifies zero-code-change overhead reduction."""
        for doc in TARGET_DOCS:
            content = doc.read_text(encoding="utf-8")
            # Should mention fact gathering and skipping unnecessary tests/reviews
            self.assertTrue(
                "InvestigationOnly" in content and ("事実" in content or "fact" in content.lower()),
                f"{doc.name} does not adequately specify InvestigationOnly mode purpose",
            )
        log_observation(
            "PLAYBOOK/INVESTIGATION_ONLY",
            f"verify InvestigationOnly overhead-reduction rule in {len(TARGET_DOCS)} docs",
            f"verified={len(TARGET_DOCS)}/{len(TARGET_DOCS)} docs",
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
        log_observation(
            "PLAYBOOK/PHILOSOPHY",
            f"verify Pragmatic Programmer & Unix references in {len(TARGET_DOCS)} docs",
            f"verified={len(TARGET_DOCS)}/{len(TARGET_DOCS)} docs",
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
        log_observation(
            "PLAYBOOK/TRACER_STREAMS",
            f"verify stdout/stderr/stdin & Human Reproducibility in {len(tracer_skills)} tracer-bullet skills",
            f"verified={len(tracer_skills)}/{len(tracer_skills)} platforms",
        )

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
        log_observation(
            "PLAYBOOK/TEST_FIRST_GWT",
            f"verify Dual-Layer GWT & Package Visibility in {len(test_first_skills)} test-first skills",
            f"verified={len(test_first_skills)}/{len(test_first_skills)} platforms",
        )

    def test_ux_problem_framing_in_investigation_and_review_skills(self):
        """Verify intent- and structure-based UX Problem Framing, Goal Drift Check, Stage 1 TaskStart gate, and Lightweight Bypass."""
        platforms = (".agent", ".antigravity", ".claude", ".codex")
        investigation_skills = [
            REPO_ROOT / p / "skills" / "investigation" / "SKILL.md" for p in platforms
        ]
        review_skills = [
            REPO_ROOT / p / "skills" / "review" / "SKILL.md" for p in platforms
        ]

        for skill_path in investigation_skills:
            self.assertTrue(skill_path.is_file(), f"Missing skill file: {skill_path}")
            content = skill_path.read_text(encoding="utf-8")
            self.assertRegex(
                content,
                r"Stage\s*1.*Problem\s*Framing",
                f"{skill_path} missing Stage 1 Problem Framing structure",
            )
            for component in ("Who", "Outcome", "Non-Goals"):
                self.assertIn(
                    component,
                    content,
                    f"{skill_path} missing Problem Frame component '{component}'",
                )
            self.assertIn(
                "Lightweight Bypass",
                content,
                f"{skill_path} missing Lightweight Bypass rule",
            )
            self.assertIn(
                "KNOWN_PATH_BUGFIX",
                content,
                f"{skill_path} missing KNOWN_PATH_BUGFIX bypass condition",
            )

        for skill_path in review_skills:
            self.assertTrue(skill_path.is_file(), f"Missing skill file: {skill_path}")
            content = skill_path.read_text(encoding="utf-8")
            self.assertIn("Goal Drift Check", content, f"{skill_path} missing Goal Drift Check")
            self.assertIn(
                "Problem Frame Alignment",
                content,
                f"{skill_path} missing structured Problem Frame Alignment check",
            )
            self.assertIn(
                "Non-Goals Boundary",
                content,
                f"{skill_path} missing structured Non-Goals Boundary check",
            )
            self.assertIn(
                "REQUIREMENTS_DRIFT",
                content,
                f"{skill_path} missing REQUIREMENTS_DRIFT back-edge action",
            )

        platform_rule_docs = [doc for doc in TARGET_DOCS if doc.name != "README.md"]
        for doc in TARGET_DOCS:
            content = doc.read_text(encoding="utf-8")
            self.assertRegex(
                content,
                r"TaskStart\[.*?\].*?-->\s*InvariantCheck",
                f"{doc.name} missing TaskStart -> InvariantCheck prerequisite flow in Mermaid",
            )
            for anchor in ("Stage 1", "Who", "Outcome", "Non-Goals"):
                self.assertIn(
                    anchor,
                    content,
                    f"{doc.name} missing Problem Frame anchor '{anchor}'",
                )

        for doc in platform_rule_docs:
            content = doc.read_text(encoding="utf-8")
            self.assertRegex(
                content,
                re.compile(
                    r"TaskStart.*Prerequisite.*Always-Active Core Invariants.*4 Playbook Modes",
                    re.DOTALL,
                ),
                f"{doc.name} missing Stage 1 TaskStart prerequisite separation before Core Invariants & Playbook Modes",
            )
            self.assertIn(
                "Lightweight Bypass",
                content,
                f"{doc.name} missing Lightweight Bypass in TaskStart gate",
            )

        log_observation(
            "PLAYBOOK/UX_PROBLEM_FRAMING",
            f"verify Problem Frame, Goal Drift Check, TaskStart gate & Lightweight Bypass across {len(investigation_skills)} investigation, {len(review_skills)} review skills, and {len(TARGET_DOCS)} docs",
            f"verified=4/4 platforms + {len(TARGET_DOCS)}/{len(TARGET_DOCS)} docs",
        )


if __name__ == "__main__":
    unittest.main()

