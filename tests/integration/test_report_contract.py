#!/usr/bin/env python3
"""
Why:
    Ensure `.codex/report-contract/` sample payloads and documentation conform
    to schema version `2.0.0`, valid capability tiers, valid evidence
    verification levels, and Shareability / Strip Private Information guidelines.

How:
    Parse `run-log.sample.jsonl`, `verification-ledger.sample.jsonl`, and
    `README.md` directly from `.codex/report-contract/` and emit `[OBS]`
    observations with the observed schema version, tier, and evidence counts.

State Table:
    | State / Scenario | Input / Condition | Expected Observable Result |
    |---|---|---|
    | SCN-008a / RUN_LOG_SAMPLE_SCHEMA | `.codex/report-contract/run-log.sample.jsonl` | `schema_version == "2.0.0"`, valid `capability_tier`, `>=1` evidence with valid `level` |
    | SCN-008b / VERIFICATION_LEDGER_SAMPLE | `.codex/report-contract/verification-ledger.sample.jsonl` | `facts.verification_level` in `{LOCAL_STATIC, LOCAL_RUNTIME, REMOTE_RUNTIME, PRODUCTION}` |
    | SCN-008c / SHAREABILITY_GUIDELINES | `.codex/report-contract/README.md` | Contains `Shareability Guidelines` and `Strip Private Information` |
"""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from contract_test_utils import ContractTestCase, REPO_ROOT  # noqa: E402


class ReportContractTests(ContractTestCase):
    def test_report_contract_schema_and_evidence_graph(self) -> None:
        """Verify report contract 2.0.0 schema, capability tiers, and verification levels."""
        self.report_scenario(
            scenario_id="SCN-008-REPORT-CONTRACT-SCHEMA",
            command="verify .codex/report-contract schema 2.0.0 and samples",
            packages=[".codex/report-contract"],
            given="Report contract specification 2.0.0 sample files and README",
            when="Validating schema version, capability tiers, and evidence verification levels",
            then="Samples adhere to schema 2.0.0, valid capability tiers, valid evidence levels, and shareability guidelines",
        )
        contract_dir = REPO_ROOT / ".codex" / "report-contract"

        run_log_sample = contract_dir / "run-log.sample.jsonl"
        self.assertTrue(run_log_sample.is_file())
        with open(run_log_sample, "r", encoding="utf-8") as fp:
            data = json.loads(fp.readline())

        self.assertEqual(data.get("schema_version"), "2.0.0")
        facts = data.get("facts", {})
        tier = facts.get("capability_tier")
        self.assertIn(tier, {"routine", "standard", "frontier"})
        evidence_list = facts.get("evidence", [])
        self.assertIsInstance(evidence_list, list)
        self.assertGreaterEqual(len(evidence_list), 1)

        valid_levels = {"LOCAL_STATIC", "LOCAL_RUNTIME", "REMOTE_RUNTIME", "PRODUCTION"}
        for ev in evidence_list:
            self.assertIn("claim", ev)
            self.assertIn("command", ev)
            self.assertIn("status", ev)
            self.assertIn(ev.get("level"), valid_levels)

        ledger_sample = contract_dir / "verification-ledger.sample.jsonl"
        with open(ledger_sample, "r", encoding="utf-8") as fp:
            ledger_data = json.loads(fp.readline())
        ledger_level = ledger_data.get("facts", {}).get("verification_level")
        self.assertIn(ledger_level, valid_levels)

        readme = contract_dir / "README.md"
        content = readme.read_text(encoding="utf-8")
        self.assertIn("Shareability Guidelines", content)
        self.assertIn("Strip Private Information", content)

        self.observe(
            "SCN-008/REPORT_CONTRACT_SCHEMA",
            "validate .codex/report-contract/{run-log,verification-ledger}.sample.jsonl + README.md",
            f"schema_version={data.get('schema_version')}, tier={tier}, evidence_count={len(evidence_list)}, ledger_level={ledger_level}, shareability_guidelines=True",
        )


if __name__ == "__main__":
    unittest.main()
