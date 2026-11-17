#!/usr/bin/env python3
"""
Why:
    Ensure `capabilities/tiers.json` defines vendor-neutral capability tiers,
    a safe fallback degradation chain, full coverage of `canonical_graph.json`
    nodes and subagent roles, and v3 Fresh-Context / Arena policies.

How:
    Load `capabilities/tiers.json` and `graph/canonical_graph.json`, validate
    schema invariants, node/role mappings, isolation/arena policies, and
    vendor neutrality, and emit `[OBS]` observations per contract state.

State Table:
    | State / Scenario | Input / Condition | Expected Observable Result |
    |---|---|---|
    | CAPABILITIES / TIER_DEFINITIONS | `capabilities/tiers.json` schema `1.2.0` | `tiers == {routine, standard, frontier}` with required metadata |
    | CAPABILITIES / FALLBACK_CHAIN | `tiers[*].fallback_tier` | `frontier -> standard -> routine -> None` (`PROMPT_DEEPENING`) |
    | CAPABILITIES / NODE_COVERAGE | `node_tier_mapping` vs `canonical_graph.json` nodes | Exact 1:1 node match; `HUMAN_DECISION=None`, all others valid tier |
    | CAPABILITIES / SUBAGENT_ROLES | `subagent_role_tier_mapping` vs graph `subagent_roles` | Every declared role mapped to `{routine, standard, frontier}` |
    | CAPABILITIES / V3_ISOLATION_ARENA | `fresh_context_isolation_policy` & `arena_comparison_policy` | `REVIEW` isolated (`frontier->standard`), `TRACER_BULLET` Arena enabled |
    | CAPABILITIES / VENDOR_NEUTRALITY | Lowercase JSON scan of `tiers.json` | 0 vendor-specific substrings (`gpt-`, `claude-`, `gemini-`, etc.) |
"""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from contract_test_utils import log_observation  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
TIERS_PATH = REPO_ROOT / "capabilities" / "tiers.json"
GRAPH_PATH = REPO_ROOT / "graph" / "canonical_graph.json"

EXPECTED_TIERS = {"routine", "standard", "frontier"}


class CapabilityTiersTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.assertTrue(cls, TIERS_PATH.is_file(), f"Missing {TIERS_PATH}")
        with open(TIERS_PATH, "r", encoding="utf-8") as fp:
            cls.data = json.load(fp)

        with open(GRAPH_PATH, "r", encoding="utf-8") as fp:
            cls.graph = json.load(fp)

    def test_tier_definitions(self):
        """Verify presence of 3 standard tiers and schema version."""
        self.assertEqual(self.data.get("schema_version"), "1.2.0")
        tiers = self.data.get("tiers", {})
        self.assertEqual(set(tiers.keys()), EXPECTED_TIERS)

        for tier_name, tier_info in tiers.items():
            self.assertIn("level", tier_info)
            self.assertIn("description", tier_info)
            self.assertIn("target_tasks", tier_info)
            self.assertIn("model_traits", tier_info)

        log_observation(
            "CAPABILITIES/TIER_DEFINITIONS",
            "inspect capabilities/tiers.json schema_version & tiers",
            f"schema_version={self.data.get('schema_version')}, tiers={sorted(tiers.keys())}",
        )

    def test_fallback_degradation_chain(self):
        """Verify safe fallback degradation policy."""
        tiers = self.data.get("tiers", {})

        # Frontier must degrade to standard
        frontier = tiers["frontier"]
        self.assertEqual(frontier.get("fallback_tier"), "standard")
        degradation = frontier.get("degradation_policy", {})
        self.assertEqual(degradation.get("target"), "standard")
        self.assertEqual(degradation.get("strategy"), "PROMPT_DEEPENING")

        # Standard falls back to routine
        standard = tiers["standard"]
        self.assertEqual(standard.get("fallback_tier"), "routine")

        # Routine has no lower tier
        routine = tiers["routine"]
        self.assertIsNone(routine.get("fallback_tier"))

        log_observation(
            "CAPABILITIES/FALLBACK_CHAIN",
            "check frontier -> standard -> routine fallback_tier",
            f"frontier->{frontier.get('fallback_tier')} ({degradation.get('strategy')}), standard->{standard.get('fallback_tier')}, routine->{routine.get('fallback_tier')}",
        )

    def test_node_coverage(self):
        """Verify that every node in canonical graph has a mapped capability tier."""
        graph_nodes = set(self.graph.get("nodes", {}).keys())
        mapping = self.data.get("node_tier_mapping", {})

        self.assertEqual(
            set(mapping.keys()),
            graph_nodes,
            f"Node tier mapping does not match canonical graph nodes: {set(mapping.keys()) ^ graph_nodes}",
        )

        for node_name, tier in mapping.items():
            if node_name == "HUMAN_DECISION":
                self.assertIsNone(tier)
            else:
                self.assertIn(tier, EXPECTED_TIERS, f"Node {node_name} mapped to unknown tier: {tier}")

        log_observation(
            "CAPABILITIES/NODE_COVERAGE",
            "compare node_tier_mapping vs canonical_graph.json nodes",
            f"mapped_nodes={len(mapping)}/{len(graph_nodes)}, HUMAN_DECISION=None",
        )

    def test_subagent_role_coverage(self):
        """Verify that every subagent role declared in canonical graph has a mapped tier."""
        declared_roles = set()
        for node_data in self.graph.get("nodes", {}).values():
            for role in node_data.get("subagent_roles", []):
                declared_roles.add(role)

        role_mapping = self.data.get("subagent_role_tier_mapping", {})
        for role in declared_roles:
            self.assertIn(role, role_mapping, f"Declared subagent role '{role}' missing tier mapping")
            self.assertIn(role_mapping[role], EXPECTED_TIERS)

        log_observation(
            "CAPABILITIES/SUBAGENT_ROLES",
            "check subagent_role_tier_mapping vs graph subagent_roles",
            f"verified_roles={len(declared_roles)}/{len(declared_roles)}",
        )

    def test_v3_isolation_and_arena_policies(self):
        """Verify v3 Fresh-Context isolation and Arena comparison tier policies."""
        isolation = self.data.get("fresh_context_isolation_policy", {})
        self.assertIn("REVIEW", isolation.get("enforced_nodes", []))
        self.assertEqual(isolation.get("minimum_tier"), "frontier")
        self.assertEqual(isolation.get("fallback_tier"), "standard")
        self.assertTrue(isolation.get("exclude_author_reasoning"))

        arena = self.data.get("arena_comparison_policy", {})
        self.assertIn("TRACER_BULLET", arena.get("enforced_nodes", []))
        self.assertEqual(arena.get("worker_tier"), "standard")
        self.assertEqual(arena.get("arbiter_tier"), "frontier")
        self.assertTrue(arena.get("require_isolated_branches"))

        log_observation(
            "CAPABILITIES/V3_ISOLATION_ARENA",
            "check fresh_context_isolation_policy & arena_comparison_policy",
            f"isolation={isolation.get('enforced_nodes')} (min={isolation.get('minimum_tier')}), arena={arena.get('enforced_nodes')} (arbiter={arena.get('arbiter_tier')})",
        )

    def test_vendor_neutrality(self):
        """Ensure no vendor-specific model strings leak into tiers.json."""
        raw_text = json.dumps(self.data).lower()
        forbidden_substrings = ["gpt-", "claude-", "gemini-", "openai", "anthropic", "deepseek"]
        for forbidden in forbidden_substrings:
            self.assertNotIn(
                forbidden,
                raw_text,
                f"Tiers definition should remain vendor-neutral, found '{forbidden}'",
            )

        log_observation(
            "CAPABILITIES/VENDOR_NEUTRALITY",
            f"scan tiers.json for {len(forbidden_substrings)} vendor prefixes",
            "vendor_leaks=0",
        )


if __name__ == "__main__":
    unittest.main()
