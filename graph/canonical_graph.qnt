// -*- mode: Bluespec; -*-
// Reference Quint specification for graph/canonical_graph.json (v3.0.0).
// Optional formal specification: `make test` does not require `quint` to be installed;
// when `quint` IS installed, run `make check-quint` to typecheck and verify invariants.

module canonical_graph {
  type Node =
    | INVESTIGATION
    | TRACER_BULLET
    | TEST_FIRST
    | REVIEW
    | ARCHITECTURE
    | DEAD_CODE_CLEANUP
    | PRE_COMMIT_LEAK_REVIEW
    | PR_READY
    | HUMAN_DECISION

  type ExecutionProfile =
    | Economy
    | Balanced
    | DeepParallel

  type DriftClassification =
    | NoChange
    | MinorUpdate
    | StructuralAdjust

  type Edge = {
    from: Node,
    to: Node,
    condition: str,
  }

  pure val ALL_NODES: Set[Node] = Set(
    INVESTIGATION,
    TRACER_BULLET,
    TEST_FIRST,
    REVIEW,
    ARCHITECTURE,
    DEAD_CODE_CLEANUP,
    PRE_COMMIT_LEAK_REVIEW,
    PR_READY,
    HUMAN_DECISION,
  )

  pure val CANONICAL_EDGES: Set[Edge] = Set(
    { from: INVESTIGATION, to: TRACER_BULLET, condition: "FACTS_ESTABLISHED" },
    { from: INVESTIGATION, to: TEST_FIRST, condition: "KNOWN_PATH_BUGFIX" },
    { from: INVESTIGATION, to: ARCHITECTURE, condition: "LARGE_BOUNDARY_STUDY" },
    { from: INVESTIGATION, to: REVIEW, condition: "AUDIT_ONLY" },
    { from: TRACER_BULLET, to: TEST_FIRST, condition: "CONTRACT_LOCKED" },
    { from: TRACER_BULLET, to: INVESTIGATION, condition: "REQUIREMENTS_AMBIGUOUS" },
    { from: TEST_FIRST, to: REVIEW, condition: "TESTS_EXPANDED" },
    { from: TEST_FIRST, to: INVESTIGATION, condition: "SPEC_GAP_DISCOVERED" },
    { from: REVIEW, to: ARCHITECTURE, condition: "QUALITY_CLEARED" },
    { from: REVIEW, to: TRACER_BULLET, condition: "DEFECT_FOUND" },
    { from: REVIEW, to: INVESTIGATION, condition: "REQUIREMENTS_DRIFT" },
    { from: REVIEW, to: DEAD_CODE_CLEANUP, condition: "CLEANUP_TRIGGERED" },
    { from: ARCHITECTURE, to: TRACER_BULLET, condition: "SPIKE_PROTOTYPE" },
    { from: ARCHITECTURE, to: DEAD_CODE_CLEANUP, condition: "NO_CHANGE_OR_MINOR" },
    { from: ARCHITECTURE, to: HUMAN_DECISION, condition: "STRUCTURAL_ADJUST" },
    { from: DEAD_CODE_CLEANUP, to: PRE_COMMIT_LEAK_REVIEW, condition: "CLEANUP_DONE" },
    { from: PRE_COMMIT_LEAK_REVIEW, to: PR_READY, condition: "PR_PACKET_READY" },
    { from: PR_READY, to: INVESTIGATION, condition: "PR_REVIEW_CHANGES_REQUESTED" },
    { from: PR_READY, to: TRACER_BULLET, condition: "PR_REVIEW_REWORK" },
  )

  pure def max_workers_for(p: ExecutionProfile): int = {
    if (p == Economy) 1
    else if (p == Balanced) 3
    else 5
  }

  var current_node: Node
  var profile: ExecutionProfile
  var drift: DriftClassification
  var halted: bool
  var leak_review_passed: bool
  var fresh_context_isolated: bool
  var author_reasoning_excluded: bool
  var parallel_workers: int
  var arena_isolated_branches: bool

  action init = {
    nondet p = oneOf(Set(Economy, Balanced, DeepParallel))
    all {
      current_node' = INVESTIGATION,
      profile' = p,
      drift' = NoChange,
      halted' = false,
      leak_review_passed' = false,
      fresh_context_isolated' = false,
      author_reasoning_excluded' = false,
      parallel_workers' = 1,
      arena_isolated_branches' = true,
    }
  }

  pure def can_transition(e: Edge, d: DriftClassification, is_halted: bool): bool = {
    if (is_halted) false
    else if (e.from == ARCHITECTURE and e.condition == "STRUCTURAL_ADJUST") d == StructuralAdjust
    else if (e.from == ARCHITECTURE and e.condition == "NO_CHANGE_OR_MINOR") d != StructuralAdjust
    else if (e.from == ARCHITECTURE and e.condition == "SPIKE_PROTOTYPE") d != StructuralAdjust
    else true
  }

  action apply_transition(e: Edge, next_drift: DriftClassification, workers: int) = all {
    current_node' = e.to,
    profile' = profile,
    drift' = if (e.to == HUMAN_DECISION) StructuralAdjust else next_drift,
    halted' = (e.to == HUMAN_DECISION),
    leak_review_passed' =
      if (e.from == PRE_COMMIT_LEAK_REVIEW and e.to == PR_READY) true
      else if (e.to == INVESTIGATION or e.to == TRACER_BULLET) false
      else leak_review_passed,
    fresh_context_isolated' = (e.to == REVIEW),
    author_reasoning_excluded' = (e.to == REVIEW),
    parallel_workers' = workers,
    arena_isolated_branches' = true,
  }

  action stutter_at_halt = all {
    current_node == HUMAN_DECISION,
    halted,
    current_node' = current_node,
    profile' = profile,
    drift' = drift,
    halted' = halted,
    leak_review_passed' = leak_review_passed,
    fresh_context_isolated' = fresh_context_isolated,
    author_reasoning_excluded' = author_reasoning_excluded,
    parallel_workers' = parallel_workers,
    arena_isolated_branches' = arena_isolated_branches,
  }

  action step = {
    if (current_node == HUMAN_DECISION) {
      stutter_at_halt
    } else {
      nondet e = oneOf(CANONICAL_EDGES)
      nondet next_drift = oneOf(Set(NoChange, MinorUpdate, StructuralAdjust))
      nondet workers = oneOf(Set(1, 2, 3, 4, 5))
      all {
        current_node == e.from,
        workers <= max_workers_for(profile),
        can_transition(e, drift, halted),
        apply_transition(e, next_drift, workers),
      }
    }
  }

  // --- Key Safety Invariants ---

  // 1. All reachable states remain within the 9 canonical nodes.
  val inv_valid_node: bool = ALL_NODES.contains(current_node)

  // 2. STRUCTURAL_ADJUST escalates to HUMAN_DECISION and halts.
  val inv_structural_adjust_halts: bool =
    (current_node == HUMAN_DECISION) implies (halted and drift == StructuralAdjust)

  // 3. Once halted at HUMAN_DECISION, execution never escapes.
  val inv_terminal_halt_no_escape: bool =
    halted implies (current_node == HUMAN_DECISION)

  // 4. Reaching PR_READY requires passing PRE_COMMIT_LEAK_REVIEW.
  val inv_pr_ready_requires_leak_review: bool =
    (current_node == PR_READY) implies leak_review_passed

  // 5. REVIEW always enforces Fresh-Context isolation and excludes author reasoning.
  val inv_fresh_context_review: bool =
    (current_node == REVIEW) implies (fresh_context_isolated and author_reasoning_excluded)

  // 6. Parallel worker count respects execution profile bounds and Arena branch isolation.
  val inv_parallel_isolation: bool =
    and {
      parallel_workers >= 1,
      parallel_workers <= max_workers_for(profile),
      (current_node == TRACER_BULLET and parallel_workers > 1) implies arena_isolated_branches,
    }

  val inv_all: bool =
    and {
      inv_valid_node,
      inv_structural_adjust_halts,
      inv_terminal_halt_no_escape,
      inv_pr_ready_requires_leak_review,
      inv_fresh_context_review,
      inv_parallel_isolation,
    }
}
