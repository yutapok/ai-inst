#!/usr/bin/env python3
"""
Stateful Bounded Model Checker for `graph/canonical_graph.json`.

Uses ONLY the Python standard library (zero external dependencies) to
exhaustively explore reachable execution states via Breadth-First Search (BFS)
up to a configurable depth bound, verifying Safety and Liveness invariants:

Safety invariants:
1. STRUCTURAL_ADJUST_HALT: Under `drift == "STRUCTURAL_ADJUST"`, the workflow
   cannot reach `DEAD_CODE_CLEANUP`, `PRE_COMMIT_LEAK_REVIEW`, or `PR_READY`.
2. TERMINAL_HALT: No transition is permitted out of a halted state
   (`HUMAN_DECISION` / `human_gate=True` / `permission_level == "TERMINAL_HALT"`).
3. LEAK_REVIEW_PASS_THROUGH: `PR_READY` cannot be reached in a cycle unless
   `PRE_COMMIT_LEAK_REVIEW` has been passed in that cycle.
4. PARALLEL_ISOLATION: Mutating, single-agent, or Arena-isolated nodes cannot
   execute parallel/arena workers on a shared (`inherit`) workspace.
5. FRESH_CONTEXT_ISOLATION: Nodes enforcing `fresh_context` and
   `exclude_author_reasoning` (e.g. `REVIEW`) cannot dispatch with inherited
   author context.

Liveness invariants:
6. DEADLOCK_FREEDOM: Every reachable non-halted state has at least one enabled
   outgoing transition, and both terminal states (`PR_READY`, `HUMAN_DECISION`)
   remain reachable across the state space.

Because BFS explores in non-decreasing order of path length, any invariant
violation produces a mathematically minimal counterexample trace.
"""

import argparse
import json
import sys
from collections import deque
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

DEFAULT_MANIFEST_PATH = Path(__file__).resolve().parents[2] / "graph" / "canonical_graph.json"
DEFAULT_MAX_DEPTH = 12

DRIFT_LEVELS = ("NONE", "MINOR_UPDATE", "STRUCTURAL_ADJUST")
DRIFT_MUTABLE_NODES = {"TRACER_BULLET", "TEST_FIRST", "REVIEW", "ARCHITECTURE"}
POST_ARCHITECTURE_TARGETS = {"DEAD_CODE_CLEANUP", "PRE_COMMIT_LEAK_REVIEW", "PR_READY"}


@dataclass(frozen=True)
class ModelState:
    """Immutable, hashable state of the stateful workflow model."""

    node: str
    profile: str
    halted: bool
    drift: str
    leak_review_passed: bool
    parallel_isolated: bool
    fresh_context_isolated: bool

    def to_dict(self) -> Dict[str, Any]:
        return {
            "node": self.node,
            "profile": self.profile,
            "halted": self.halted,
            "drift": self.drift,
            "leak_review_passed": self.leak_review_passed,
            "parallel_isolated": self.parallel_isolated,
            "fresh_context_isolated": self.fresh_context_isolated,
        }


@dataclass(frozen=True)
class TraceStep:
    """Single step in a counterexample trace."""

    step: int
    action: str
    condition: str
    from_state: Optional[ModelState]
    to_state: ModelState

    def to_dict(self) -> Dict[str, Any]:
        return {
            "step": self.step,
            "action": self.action,
            "condition": self.condition,
            "from_state": self.from_state.to_dict() if self.from_state else None,
            "to_state": self.to_state.to_dict(),
        }


@dataclass(frozen=True)
class InvariantViolation:
    """Detected Safety or Liveness violation with minimal counterexample trace."""

    invariant: str
    category: str  # "SAFETY" or "LIVENESS"
    message: str
    trace: Tuple[TraceStep, ...]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "invariant": self.invariant,
            "category": self.category,
            "message": self.message,
            "trace_length": len(self.trace),
            "trace": [t.to_dict() for t in self.trace],
        }


@dataclass(frozen=True)
class CheckerPolicy:
    """Guard configuration. Defaults enforce all canonical graph invariants."""

    enforce_cleanup_drift_guard: bool = True
    enforce_terminal_halt: bool = True
    enforce_leak_review_gate: bool = True
    enforce_parallel_isolation: bool = True
    enforce_fresh_context_isolation: bool = True


@dataclass
class ModelCheckReport:
    """Result of bounded exhaustive model checking."""

    passed: bool
    max_depth: int
    states_explored: int
    transitions_explored: int
    profiles_checked: Tuple[str, ...]
    verified_invariants: Tuple[str, ...]
    violations: Tuple[InvariantViolation, ...]
    goals_reached: Dict[str, Set[str]]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "passed": self.passed,
            "max_depth": self.max_depth,
            "states_explored": self.states_explored,
            "transitions_explored": self.transitions_explored,
            "profiles_checked": list(self.profiles_checked),
            "verified_invariants": list(self.verified_invariants),
            "goals_reached": {k: sorted(v) for k, v in self.goals_reached.items()},
            "violations": [v.to_dict() for v in self.violations],
        }


def format_trace(trace: Tuple[TraceStep, ...]) -> str:
    """Render a minimal counterexample trace in human-readable form."""
    lines: List[str] = []
    for item in trace:
        s = item.to_state
        if item.from_state is None:
            lines.append(
                f"  [{item.step}] INIT -> {s.node} "
                f"(profile={s.profile}, drift={s.drift}, halted={s.halted}, "
                f"leak_review={s.leak_review_passed}, parallel_iso={s.parallel_isolated}, "
                f"fresh_ctx={s.fresh_context_isolated})"
            )
        else:
            lines.append(
                f"  [{item.step}] {item.from_state.node} --({item.action} [{item.condition}])--> {s.node} "
                f"(drift={s.drift}, halted={s.halted}, leak_review={s.leak_review_passed}, "
                f"parallel_iso={s.parallel_isolated}, fresh_ctx={s.fresh_context_isolated})"
            )
    return "\n".join(lines)


class BoundedModelChecker:
    """Exhaustive BFS bounded model checker for canonical_graph.json."""

    ALL_INVARIANTS = (
        "STRUCTURAL_ADJUST_HALT",
        "TERMINAL_HALT",
        "LEAK_REVIEW_PASS_THROUGH",
        "PARALLEL_ISOLATION",
        "FRESH_CONTEXT_ISOLATION",
        "DEADLOCK_FREEDOM",
    )

    def __init__(self, manifest: Dict[str, Any], policy: Optional[CheckerPolicy] = None):
        self.manifest = manifest
        self.policy = policy or CheckerPolicy()
        self.nodes: Dict[str, Dict[str, Any]] = manifest.get("nodes", {})
        self.edges: List[Dict[str, Any]] = manifest.get("edges", [])
        self.profiles: Dict[str, Dict[str, Any]] = manifest.get("execution_profiles", {})
        self.entry_node: str = manifest.get("entry_node", "INVESTIGATION")

        self._outgoing: Dict[str, List[Dict[str, Any]]] = {}
        for edge in self.edges:
            self._outgoing.setdefault(edge["from"], []).append(edge)

    def _is_terminal_halt_node(self, node_id: str) -> bool:
        info = self.nodes.get(node_id, {})
        return bool(info.get("human_gate")) or info.get("permission_level") == "TERMINAL_HALT"

    def _initial_states(self) -> List[ModelState]:
        halted = self._is_terminal_halt_node(self.entry_node)
        profile_names = sorted(self.profiles.keys()) if self.profiles else ["balanced"]
        return [
            ModelState(
                node=self.entry_node,
                profile=prof,
                halted=halted,
                drift="NONE",
                leak_review_passed=False,
                parallel_isolated=True,
                fresh_context_isolated=True,
            )
            for prof in profile_names
        ]

    def _drift_options(self, node_id: str, current_drift: str) -> Tuple[str, ...]:
        if current_drift == "STRUCTURAL_ADJUST":
            return ("STRUCTURAL_ADJUST",)
        if node_id in DRIFT_MUTABLE_NODES:
            if current_drift == "NONE":
                return DRIFT_LEVELS
            return (current_drift, "STRUCTURAL_ADJUST")
        return (current_drift,)

    def successors(self, state: ModelState) -> List[Tuple[str, str, ModelState]]:
        """Generate all enabled (action, condition, next_state) transitions from `state`."""
        transitions: List[Tuple[str, str, ModelState]] = []

        if state.halted and self.policy.enforce_terminal_halt:
            return transitions

        node_info = self.nodes.get(state.node, {})
        profile_cfg = self.profiles.get(state.profile, {})
        allow_subagents = bool(profile_cfg.get("allow_subagents", True))

        # Model intra-node dispatch actions when subagents are permitted
        if allow_subagents:
            require_isolated = (
                node_info.get("execution_topology") == "SINGLE_AGENT"
                or node_info.get("permission_level") == "WORKSPACE_MUTATE"
                or bool(node_info.get("arena_policy", {}).get("require_isolated_branches", False))
            )
            if require_isolated and not self.policy.enforce_parallel_isolation and state.parallel_isolated:
                transitions.append((
                    "DISPATCH_SHARED_WORKSPACE",
                    "WORKSPACE_INHERIT",
                    replace(state, parallel_isolated=False),
                ))

            isolation_policy = node_info.get("isolation_policy", {})
            if (
                isolation_policy.get("fresh_context")
                and isolation_policy.get("exclude_author_reasoning")
                and not self.policy.enforce_fresh_context_isolation
                and state.fresh_context_isolated
            ):
                transitions.append((
                    "DISPATCH_INHERITED_CONTEXT",
                    "INHERIT_AUTHOR_REASONING",
                    replace(state, fresh_context_isolated=False),
                ))

        # Model graph edge transitions
        for edge in self._outgoing.get(state.node, []):
            target = edge["to"]
            condition = edge.get("condition", "")
            edge_type = edge.get("type", "FORWARD")

            for next_drift in self._drift_options(state.node, state.drift):
                if not self._edge_guard_allows(state.node, target, condition, next_drift):
                    continue

                next_leak_passed = state.leak_review_passed
                final_drift = next_drift

                if state.node == "PRE_COMMIT_LEAK_REVIEW" and target == "PR_READY":
                    next_leak_passed = True
                elif state.node == "PR_READY" and edge_type == "BACK_EDGE":
                    # New rework cycle resets leak review and clears prior drift
                    next_leak_passed = False
                    final_drift = "NONE"

                next_state = ModelState(
                    node=target,
                    profile=state.profile,
                    halted=self._is_terminal_halt_node(target),
                    drift=final_drift,
                    leak_review_passed=next_leak_passed,
                    parallel_isolated=state.parallel_isolated,
                    fresh_context_isolated=state.fresh_context_isolated,
                )
                transitions.append((edge_type, condition, next_state))

        return transitions

    def _edge_guard_allows(self, src: str, dst: str, condition: str, drift: str) -> bool:
        if src == "ARCHITECTURE":
            if condition == "STRUCTURAL_ADJUST":
                return drift == "STRUCTURAL_ADJUST"
            if condition == "NO_CHANGE_OR_MINOR":
                return drift != "STRUCTURAL_ADJUST"
            if condition == "SPIKE_PROTOTYPE":
                return drift != "STRUCTURAL_ADJUST"

        if src == "REVIEW" and dst == "DEAD_CODE_CLEANUP" and condition == "CLEANUP_TRIGGERED":
            if self.policy.enforce_cleanup_drift_guard:
                return drift != "STRUCTURAL_ADJUST"
            return True

        if dst == "PR_READY" and self.policy.enforce_leak_review_gate:
            return src == "PRE_COMMIT_LEAK_REVIEW"

        return True

    def _check_transition_safety(
        self,
        prev_state: ModelState,
        next_state: ModelState,
        trace: Tuple[TraceStep, ...],
        found_violations: Dict[str, InvariantViolation],
    ) -> None:
        if prev_state.halted and "TERMINAL_HALT" not in found_violations:
            found_violations["TERMINAL_HALT"] = InvariantViolation(
                invariant="TERMINAL_HALT",
                category="SAFETY",
                message=f"Transition executed out of halted state '{prev_state.node}' -> '{next_state.node}'.",
                trace=trace,
            )

        if (
            next_state.drift == "STRUCTURAL_ADJUST"
            and next_state.node in POST_ARCHITECTURE_TARGETS
            and "STRUCTURAL_ADJUST_HALT" not in found_violations
        ):
            found_violations["STRUCTURAL_ADJUST_HALT"] = InvariantViolation(
                invariant="STRUCTURAL_ADJUST_HALT",
                category="SAFETY",
                message=(
                    f"Reached '{next_state.node}' under STRUCTURAL_ADJUST drift "
                    f"without halting at HUMAN_DECISION."
                ),
                trace=trace,
            )

        if (
            next_state.node == "PR_READY"
            and not next_state.leak_review_passed
            and "LEAK_REVIEW_PASS_THROUGH" not in found_violations
        ):
            found_violations["LEAK_REVIEW_PASS_THROUGH"] = InvariantViolation(
                invariant="LEAK_REVIEW_PASS_THROUGH",
                category="SAFETY",
                message="Reached PR_READY without passing through PRE_COMMIT_LEAK_REVIEW.",
                trace=trace,
            )

        if not next_state.parallel_isolated and "PARALLEL_ISOLATION" not in found_violations:
            found_violations["PARALLEL_ISOLATION"] = InvariantViolation(
                invariant="PARALLEL_ISOLATION",
                category="SAFETY",
                message=f"Shared workspace ('inherit') mutation permitted in state '{next_state.node}'.",
                trace=trace,
            )

        if not next_state.fresh_context_isolated and "FRESH_CONTEXT_ISOLATION" not in found_violations:
            found_violations["FRESH_CONTEXT_ISOLATION"] = InvariantViolation(
                invariant="FRESH_CONTEXT_ISOLATION",
                category="SAFETY",
                message=f"Fresh-Context isolation violated in '{next_state.node}' (inherited author context).",
                trace=trace,
            )

    def check(self, max_depth: int = DEFAULT_MAX_DEPTH) -> ModelCheckReport:
        """Run exhaustive bounded BFS and verify all Safety and Liveness invariants."""
        if max_depth < 1:
            raise ValueError("max_depth must be >= 1")

        init_states = self._initial_states()
        visited: Dict[ModelState, Tuple[TraceStep, ...]] = {}
        queue: deque[Tuple[ModelState, int]] = deque()
        adj: Dict[ModelState, List[ModelState]] = {}
        rev_adj: Dict[ModelState, List[ModelState]] = {}
        goals_reached: Dict[str, Set[str]] = {s.profile: set() for s in init_states}
        found_violations: Dict[str, InvariantViolation] = {}

        for init_state in init_states:
            init_trace = (
                TraceStep(
                    step=0,
                    action="INIT",
                    condition="ENTRY",
                    from_state=None,
                    to_state=init_state,
                ),
            )
            visited[init_state] = init_trace
            queue.append((init_state, 0))

        transitions_explored = 0

        while queue:
            state, depth = queue.popleft()
            trace = visited[state]

            if state.node in ("PR_READY", "HUMAN_DECISION"):
                goals_reached.setdefault(state.profile, set()).add(state.node)

            succs = self.successors(state)

            # Deadlock check on every reachable non-halted state
            if not state.halted and not succs and "DEADLOCK_FREEDOM" not in found_violations:
                found_violations["DEADLOCK_FREEDOM"] = InvariantViolation(
                    invariant="DEADLOCK_FREEDOM",
                    category="LIVENESS",
                    message=f"Deadlock: non-halted state '{state.node}' (drift={state.drift}) has no enabled transitions.",
                    trace=trace,
                )

            for action, condition, next_state in succs:
                transitions_explored += 1
                adj.setdefault(state, []).append(next_state)
                rev_adj.setdefault(next_state, []).append(state)

                step_trace = trace + (
                    TraceStep(
                        step=len(trace),
                        action=action,
                        condition=condition,
                        from_state=state,
                        to_state=next_state,
                    ),
                )

                self._check_transition_safety(state, next_state, step_trace, found_violations)

                if next_state not in visited and depth + 1 <= max_depth:
                    visited[next_state] = step_trace
                    queue.append((next_state, depth + 1))

        # Liveness: reverse BFS from terminal states in discovered state graph
        if "DEADLOCK_FREEDOM" not in found_violations:
            can_reach_terminal: Set[ModelState] = {
                s for s in visited if s.node in ("PR_READY", "HUMAN_DECISION")
            }
            rev_q: deque[ModelState] = deque(can_reach_terminal)
            while rev_q:
                curr = rev_q.popleft()
                for prev in rev_adj.get(curr, []):
                    if prev not in can_reach_terminal:
                        can_reach_terminal.add(prev)
                        rev_q.append(prev)

            # Only flag states at depth < max_depth that cannot reach any terminal state
            for s, tr in visited.items():
                if not s.halted and len(tr) - 1 < max_depth and s not in can_reach_terminal:
                    found_violations["DEADLOCK_FREEDOM"] = InvariantViolation(
                        invariant="DEADLOCK_FREEDOM",
                        category="LIVENESS",
                        message=f"Livelock/no-progress: state '{s.node}' (drift={s.drift}) cannot reach PR_READY or HUMAN_DECISION.",
                        trace=tr,
                    )
                    break

            for prof, reached in goals_reached.items():
                missing = {"PR_READY", "HUMAN_DECISION"} - reached
                if missing and "DEADLOCK_FREEDOM" not in found_violations:
                    found_violations["DEADLOCK_FREEDOM"] = InvariantViolation(
                        invariant="DEADLOCK_FREEDOM",
                        category="LIVENESS",
                        message=f"Profile '{prof}' failed to reach terminal states {sorted(missing)} within depth {max_depth}.",
                        trace=visited[next(s for s in init_states if s.profile == prof)],
                    )

        ordered_violations = tuple(found_violations[k] for k in self.ALL_INVARIANTS if k in found_violations)
        return ModelCheckReport(
            passed=len(ordered_violations) == 0,
            max_depth=max_depth,
            states_explored=len(visited),
            transitions_explored=transitions_explored,
            profiles_checked=tuple(sorted(goals_reached.keys())),
            verified_invariants=self.ALL_INVARIANTS,
            violations=ordered_violations,
            goals_reached=goals_reached,
        )


def check_manifest(
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    max_depth: int = DEFAULT_MAX_DEPTH,
    policy: Optional[CheckerPolicy] = None,
) -> ModelCheckReport:
    """Load a graph manifest JSON file and run bounded model checking."""
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Manifest not found: {manifest_path}")
    with open(manifest_path, "r", encoding="utf-8") as fp:
        manifest = json.load(fp)
    checker = BoundedModelChecker(manifest, policy=policy)
    return checker.check(max_depth=max_depth)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stateful bounded model checker for graph/canonical_graph.json (Python stdlib only)."
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=DEFAULT_MANIFEST_PATH,
        help="Path to canonical_graph.json manifest",
    )
    parser.add_argument(
        "--max-depth",
        type=int,
        default=DEFAULT_MAX_DEPTH,
        help=f"Maximum BFS exploration depth (default: {DEFAULT_MAX_DEPTH})",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON report",
    )
    args = parser.parse_args(argv)

    try:
        report = check_manifest(args.manifest, max_depth=args.max_depth)
    except (FileNotFoundError, json.JSONDecodeError, ValueError) as exc:
        if args.json:
            print(json.dumps({"error": str(exc)}, indent=2), file=sys.stderr)
        else:
            print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report.to_dict(), indent=2))
    else:
        status = "PASS" if report.passed else "FAIL"
        print(
            f"[MODEL_CHECKER] {status}: states={report.states_explored}, "
            f"transitions={report.transitions_explored}, max_depth={report.max_depth}, "
            f"profiles={list(report.profiles_checked)}"
        )
        if report.passed:
            print(f"[MODEL_CHECKER] Verified invariants: {', '.join(report.verified_invariants)}")
        else:
            for v in report.violations:
                print(f"\n[VIOLATION] {v.invariant} ({v.category}): {v.message}")
                print(format_trace(v.trace))

    return 0 if report.passed else 1


if __name__ == "__main__":
    sys.exit(main())
