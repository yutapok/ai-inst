#!/usr/bin/env python3
"""
Why:
    Ensure the optional Quint reference specification (`graph/canonical_graph.qnt`)
    stays strictly synchronized with `graph/canonical_graph.json` (v3.0.0) without
    node or transition drift, and verify that `make test` / `make check-quint`
    exit 0 even when the `quint` CLI is not installed.

How:
    Parse `type Node`, `ALL_NODES`, `CANONICAL_EDGES`, and key invariant
    definitions from `graph/canonical_graph.qnt` using Python stdlib only,
    compare them against `graph/canonical_graph.json`, self-test drift detection
    on mutated `.qnt` inputs, and optionally run `quint typecheck` if installed.

State Table:
    | State / Scenario | Input / Condition | Expected Observable Result |
    |---|---|---|
    | QUINT / INVARIANTS_DEFINED | `graph/canonical_graph.qnt` | Module, `init`, `step`, and 7 safety invariants declared |
    | QUINT / NO_GRAPH_DRIFT | `.qnt` vs `canonical_graph.json` | 9/9 nodes and 19/19 `(from, to, condition)` edges match |
    | QUINT / DRIFT_DETECTION_SELF_TEST | Mutated `.qnt` (node/edge drift) | `detect_quint_drift` flags missing/extra nodes and edges |
    | QUINT / MAKEFILE_TARGET | `make check-quint` | Target exists in `Makefile` and exits 0 without `quint` |
    | QUINT / OPTIONAL_CLI_TYPECHECK | `quint` binary in PATH | Skipped cleanly if absent; exits 0 on `quint typecheck` if present |
"""

import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from typing import Any, Dict, Set, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from contract_test_utils import log_observation  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
MANIFEST_PATH = REPO_ROOT / "graph" / "canonical_graph.json"
QUINT_SPEC_PATH = REPO_ROOT / "graph" / "canonical_graph.qnt"
MAKEFILE_PATH = REPO_ROOT / "Makefile"

EdgeTriple = Tuple[str, str, str]

REQUIRED_INVARIANTS = (
    "inv_valid_node",
    "inv_structural_adjust_halts",
    "inv_terminal_halt_no_escape",
    "inv_pr_ready_requires_leak_review",
    "inv_fresh_context_review",
    "inv_parallel_isolation",
    "inv_all",
)


def _strip_line_comments(text: str) -> str:
    return "\n".join(line.split("//", 1)[0] for line in text.splitlines())


def parse_quint_spec(qnt_text: str) -> Tuple[Set[str], Set[str], Set[EdgeTriple]]:
    """Extract Node variants, ALL_NODES entries, and CANONICAL_EDGES triples."""
    clean = _strip_line_comments(qnt_text)

    node_type_match = re.search(
        r"type\s+Node\s*=\s*(.*?)(?:\n\s*(?:type|pure|var|val|action|def|\}))",
        clean,
        re.DOTALL,
    )
    if not node_type_match:
        raise ValueError("Could not find `type Node = ...` block in .qnt spec")
    type_nodes = set(re.findall(r"\b([A-Z][A-Z0-9_]+)\b", node_type_match.group(1)))

    all_nodes_match = re.search(
        r"pure\s+val\s+ALL_NODES\s*:\s*Set\[Node\]\s*=\s*Set\((.*?)\)",
        clean,
        re.DOTALL,
    )
    if not all_nodes_match:
        raise ValueError("Could not find `pure val ALL_NODES: Set[Node] = Set(...)` in .qnt spec")
    all_nodes = set(re.findall(r"\b([A-Z][A-Z0-9_]+)\b", all_nodes_match.group(1)))

    edges_match = re.search(
        r"pure\s+val\s+CANONICAL_EDGES\s*:\s*Set\[Edge\]\s*=\s*Set\((.*?)\n\s*\)",
        clean,
        re.DOTALL,
    )
    if not edges_match:
        raise ValueError("Could not find `pure val CANONICAL_EDGES: Set[Edge] = Set(...)` in .qnt spec")

    edge_pattern = re.compile(
        r"\{\s*from\s*:\s*([A-Z][A-Z0-9_]+)\s*,\s*to\s*:\s*([A-Z][A-Z0-9_]+)\s*,\s*condition\s*:\s*\"([A-Z0-9_]+)\"\s*\}"
    )
    edges: Set[EdgeTriple] = set(edge_pattern.findall(edges_match.group(1)))
    return type_nodes, all_nodes, edges


def detect_quint_drift(qnt_text: str, manifest: Dict[str, Any]) -> Dict[str, Any]:
    """Compare parsed `.qnt` nodes and edges against `canonical_graph.json`."""
    type_nodes, all_nodes, qnt_edges = parse_quint_spec(qnt_text)
    manifest_nodes = set(manifest.get("nodes", {}).keys())
    manifest_edges: Set[EdgeTriple] = {
        (e["from"], e["to"], e["condition"]) for e in manifest.get("edges", [])
    }

    missing_type_nodes = sorted(manifest_nodes - type_nodes)
    extra_type_nodes = sorted(type_nodes - manifest_nodes)
    missing_all_nodes = sorted(manifest_nodes - all_nodes)
    extra_all_nodes = sorted(all_nodes - manifest_nodes)
    missing_edges = sorted(manifest_edges - qnt_edges)
    extra_edges = sorted(qnt_edges - manifest_edges)

    has_drift = any(
        (
            missing_type_nodes,
            extra_type_nodes,
            missing_all_nodes,
            extra_all_nodes,
            missing_edges,
            extra_edges,
        )
    )
    return {
        "has_drift": has_drift,
        "missing_type_nodes": missing_type_nodes,
        "extra_type_nodes": extra_type_nodes,
        "missing_all_nodes": missing_all_nodes,
        "extra_all_nodes": extra_all_nodes,
        "missing_edges": missing_edges,
        "extra_edges": extra_edges,
        "node_count": len(type_nodes),
        "edge_count": len(qnt_edges),
    }


class QuintReferenceSpecTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.assertTrue(cls, MANIFEST_PATH.is_file(), f"Missing {MANIFEST_PATH}")
        cls.assertTrue(cls, QUINT_SPEC_PATH.is_file(), f"Missing {QUINT_SPEC_PATH}")
        cls.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        cls.qnt_text = QUINT_SPEC_PATH.read_text(encoding="utf-8")

    def test_quint_spec_declares_module_actions_and_invariants(self) -> None:
        """Verify canonical_graph.qnt declares module, init/step, and key invariants."""
        clean = _strip_line_comments(self.qnt_text)
        self.assertRegex(clean, r"\bmodule\s+canonical_graph\s*\{")
        self.assertRegex(clean, r"\baction\s+init\s*=")
        self.assertRegex(clean, r"\baction\s+step\s*=")
        for inv in REQUIRED_INVARIANTS:
            self.assertRegex(
                clean,
                rf"\bval\s+{inv}\b",
                f"Missing required Quint invariant `{inv}` in {QUINT_SPEC_PATH}",
            )

        log_observation(
            "QUINT/INVARIANTS_DEFINED",
            "verify canonical_graph.qnt module, init/step & 7 safety invariants",
            f"invariants_found={len(REQUIRED_INVARIANTS)}/{len(REQUIRED_INVARIANTS)}",
        )

    def test_quint_spec_matches_canonical_graph_without_drift(self) -> None:
        """Detect any node or transition drift between canonical_graph.qnt and canonical_graph.json."""
        report = detect_quint_drift(self.qnt_text, self.manifest)
        self.assertFalse(
            report["has_drift"],
            f"Drift detected between {QUINT_SPEC_PATH.name} and {MANIFEST_PATH.name}: {report}",
        )
        self.assertEqual(report["node_count"], len(self.manifest["nodes"]))
        self.assertEqual(report["edge_count"], len(self.manifest["edges"]))

        log_observation(
            "QUINT/NO_GRAPH_DRIFT",
            "compare canonical_graph.qnt nodes & edges against canonical_graph.json",
            f"nodes={report['node_count']}/9, edges={report['edge_count']}/19, drift=False",
        )

    def test_drift_detection_catches_node_and_edge_mutations(self) -> None:
        """Self-test: mutated .qnt specs with node or transition drift must be flagged."""
        # 1. Remove a node from ALL_NODES and add a phantom node
        mutated_node_qnt = self.qnt_text.replace("    PR_READY,\n", "    PHANTOM_NODE,\n", 1)
        node_drift = detect_quint_drift(mutated_node_qnt, self.manifest)
        self.assertTrue(node_drift["has_drift"])
        self.assertEqual(node_drift["missing_all_nodes"], ["PR_READY"])
        self.assertEqual(node_drift["extra_all_nodes"], ["PHANTOM_NODE"])

        # 2. Mutate an edge condition
        mutated_edge_qnt = self.qnt_text.replace('"STRUCTURAL_ADJUST"', '"DRIFTED_CONDITION"', 1)
        edge_drift = detect_quint_drift(mutated_edge_qnt, self.manifest)
        self.assertTrue(edge_drift["has_drift"])
        self.assertEqual(
            edge_drift["missing_edges"],
            [("ARCHITECTURE", "HUMAN_DECISION", "STRUCTURAL_ADJUST")],
        )
        self.assertEqual(
            edge_drift["extra_edges"],
            [("ARCHITECTURE", "HUMAN_DECISION", "DRIFTED_CONDITION")],
        )

        log_observation(
            "QUINT/DRIFT_DETECTION_SELF_TEST",
            "run detect_quint_drift on mutated node & edge .qnt variants",
            "node_drift=caught, edge_drift=caught",
        )

    def test_makefile_check_quint_target_documented_and_safe(self) -> None:
        """Verify `make check-quint` exists and exits 0 even when quint is not installed."""
        makefile_text = MAKEFILE_PATH.read_text(encoding="utf-8")
        self.assertIn("check-quint:", makefile_text)
        proc = subprocess.run(
            ["make", "check-quint"],
            cwd=REPO_ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"make check-quint failed (exit={proc.returncode}):\n{proc.stdout}\n{proc.stderr}",
        )

        log_observation(
            "QUINT/MAKEFILE_TARGET",
            "make check-quint",
            f"exit={proc.returncode}, quint_installed={shutil.which('quint') is not None}",
        )

    @unittest.skipUnless(shutil.which("quint"), "quint CLI not installed (optional)")
    def test_optional_quint_cli_typecheck(self) -> None:
        """If `quint` is installed, verify `quint typecheck` succeeds on canonical_graph.qnt."""
        proc = subprocess.run(
            ["quint", "typecheck", str(QUINT_SPEC_PATH)],
            cwd=REPO_ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"quint typecheck failed:\n{proc.stdout}\n{proc.stderr}",
        )
        log_observation(
            "QUINT/OPTIONAL_CLI_TYPECHECK",
            "quint typecheck graph/canonical_graph.qnt",
            f"exit={proc.returncode}",
        )


if __name__ == "__main__":
    unittest.main()
