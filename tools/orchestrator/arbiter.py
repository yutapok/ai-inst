#!/usr/bin/env python3
"""
Automated Contract-Based Arbiter & Arena for Competitive Tracer Bullet Spikes.

Evaluates competing branches or candidate implementations:
1. Checks out each candidate in an isolated temporary git worktree.
2. Executes the real contract test command (test_command) in the worktree.
3. Executes the CLI Contract Linter (tools/cli_linter/lint_cli.py or lint_command).
4. Measures Git diff stats and KISS complexity metrics against baseline.
5. Applies the Floor Gate to exclude failing or STRUCTURAL_ADJUST candidates.
6. Outputs an Arena comparison JSON with KISS, diff, and design tradeoffs.
"""

import argparse
import ast
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_CLI_LINTER = REPO_ROOT / "tools" / "cli_linter" / "lint_cli.py"
AUTO_CLI_SPEC_CANDIDATES = (
    "cli_spec.json",
    "contracts/cli_spec.json",
    "docs/cli_spec.json",
)


def _to_text(data: Any) -> str:
    """Safely converts subprocess output (str, bytes, or None) to str."""
    if data is None:
        return ""
    if isinstance(data, bytes):
        return data.decode("utf-8", errors="replace")
    return str(data)


def _run_cmd(
    cmd: Any,
    cwd: Path,
    shell: bool = False,
    timeout: int = 120,
) -> subprocess.CompletedProcess:
    """Runs a subprocess command with captured output and timeout."""
    try:
        return subprocess.run(
            cmd,
            cwd=cwd,
            shell=shell,
            capture_output=True,
            text=True,
            check=False,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        stdout = _to_text(exc.stdout)
        stderr = _to_text(exc.stderr)
        timeout_msg = f"Command timed out after {timeout}s"
        combined_err = f"{stderr}\n{timeout_msg}".strip() if stderr else timeout_msg
        return subprocess.CompletedProcess(
            args=cmd,
            returncode=124,
            stdout=stdout,
            stderr=combined_err,
        )


def _is_safe_git_ref(ref: str) -> bool:
    """Validates git ref/branch name to prevent option injection."""
    if not ref or ref.startswith("-"):
        return False
    if any(ch.isspace() or ord(ch) < 32 for ch in ref):
        return False
    return True


def _tail(text: str, max_lines: int = 15) -> str:
    """Returns the last max_lines of text for concise error reporting."""
    lines = [line for line in text.strip().splitlines() if line.strip()]
    if len(lines) <= max_lines:
        return "\n".join(lines)
    return "\n".join(lines[-max_lines:])


def _collect_diff_stats(
    repo_root: Path, baseline_ref: str, branch_name: str
) -> Dict[str, Any]:
    """Collects exact file and line diff statistics against baseline_ref."""
    numstat = _run_cmd(
        ["git", "diff", "--numstat", f"{baseline_ref}...{branch_name}", "--"],
        cwd=repo_root,
    )
    insertions = 0
    deletions = 0
    changed_files: List[str] = []

    for line in numstat.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) != 3:
            continue
        ins_str, del_str, filepath = parts
        changed_files.append(filepath)
        if ins_str.isdigit():
            insertions += int(ins_str)
        if del_str.isdigit():
            deletions += int(del_str)

    added_proc = _run_cmd(
        [
            "git",
            "diff",
            "--diff-filter=A",
            "--name-only",
            f"{baseline_ref}...{branch_name}",
            "--",
        ],
        cwd=repo_root,
    )
    new_files = [f for f in added_proc.stdout.splitlines() if f.strip()]

    return {
        "lines": insertions + deletions,
        "insertions": insertions,
        "deletions": deletions,
        "files_changed": len(changed_files),
        "new_files": len(new_files),
        "changed_files": changed_files,
    }


def _analyze_python_complexity(
    worktree_dir: Path, changed_files: List[str]
) -> Dict[str, int]:
    """Computes max function length and function count across changed .py files."""
    max_func_lines = 0
    func_count = 0

    for rel_path in changed_files:
        if not rel_path.endswith(".py"):
            continue
        full_path = worktree_dir / rel_path
        if not full_path.is_file():
            continue
        try:
            tree = ast.parse(full_path.read_text(encoding="utf-8"))
        except (OSError, SyntaxError):
            continue

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                func_count += 1
                end_lineno = getattr(node, "end_lineno", node.lineno)
                length = max(1, end_lineno - node.lineno + 1)
                if length > max_func_lines:
                    max_func_lines = length

    return {
        "python_functions": func_count,
        "max_function_lines": max_func_lines,
    }


def _compute_kiss_metrics(
    diff_stats: Dict[str, Any],
    complexity: Optional[Dict[str, int]] = None,
) -> Dict[str, Any]:
    """Computes deterministic KISS score (0-100, higher is simpler) and summary."""
    diff_lines = diff_stats.get("lines", 0)
    files_changed = diff_stats.get("files_changed", 0)
    new_files = diff_stats.get("new_files", 0)
    max_func_lines = (complexity or {}).get("max_function_lines", 0)

    penalty = (
        min(40.0, diff_lines * 0.15)
        + min(25.0, files_changed * 3.0)
        + min(15.0, new_files * 5.0)
        + min(20.0, max(0, max_func_lines - 25) * 0.5)
    )
    score = round(max(0.0, min(100.0, 100.0 - penalty)), 1)

    parts = [f"{diff_lines} diff lines across {files_changed} file(s)"]
    if new_files:
        parts.append(f"{new_files} new file(s)")
    if max_func_lines:
        parts.append(f"max function {max_func_lines} lines")

    return {
        "score": score,
        "diff_lines": diff_lines,
        "files_changed": files_changed,
        "new_files": new_files,
        "max_function_lines": max_func_lines,
        "summary": ", ".join(parts),
    }


def _resolve_trusted_linter(repo_root: Path) -> Path:
    """Resolves the CLI linter from the trusted baseline repo, never the candidate worktree."""
    repo_linter = repo_root / "tools" / "cli_linter" / "lint_cli.py"
    if repo_linter.is_file():
        return repo_linter
    return DEFAULT_CLI_LINTER


def _discover_cli_spec(
    repo_root: Path, worktree_dir: Path, baseline_ref: str
) -> Optional[str]:
    """Discovers CLI spec path from baseline first, then candidate worktree."""
    for candidate_spec in AUTO_CLI_SPEC_CANDIDATES:
        chk = _run_cmd(
            ["git", "cat-file", "-e", f"{baseline_ref}:{candidate_spec}"],
            cwd=repo_root,
        )
        if chk.returncode == 0 or (worktree_dir / candidate_spec).is_file():
            return candidate_spec
    return None


def _run_cli_linter(
    repo_root: Path,
    worktree_dir: Path,
    baseline_ref: str,
    lint_command: Optional[str] = None,
    cli_spec_path: Optional[str] = None,
    baseline_cli_spec: Optional[Path] = None,
    current_cli_spec: Optional[Path] = None,
    timeout: int = 120,
) -> Dict[str, Any]:
    """Runs CLI linter against the candidate worktree."""
    if lint_command:
        proc = _run_cmd(lint_command, cwd=worktree_dir, shell=True, timeout=timeout)
        return _parse_linter_result(proc, command=lint_command)

    linter_script = _resolve_trusted_linter(repo_root)
    if not linter_script.is_file():
        return {
            "executed": False,
            "passed": True,
            "status": "SKIPPED_NO_LINTER",
            "drift": "NO_CHANGE",
            "exit_code": 0,
        }

    # Explicit baseline/current spec files
    if baseline_cli_spec and current_cli_spec:
        curr_path = (
            current_cli_spec
            if current_cli_spec.is_absolute()
            else worktree_dir / current_cli_spec
        )
        if baseline_cli_spec.is_file() and not curr_path.is_file():
            return {
                "executed": True,
                "passed": False,
                "status": "CONTRACT_DELETED",
                "drift": "STRUCTURAL_ADJUST",
                "exit_code": 1,
                "output_tail": f"Candidate removed baseline CLI spec: {curr_path.name}",
            }
        cmd = [
            sys.executable,
            str(linter_script),
            "--baseline",
            str(baseline_cli_spec),
            "--current",
            str(curr_path),
        ]
        proc = _run_cmd(cmd, cwd=worktree_dir, timeout=timeout)
        return _parse_linter_result(proc, command=" ".join(cmd))

    # Relative cli_spec_path (or auto-discovered spec) compared between baseline_ref and worktree
    rel_spec = cli_spec_path or _discover_cli_spec(repo_root, worktree_dir, baseline_ref)

    if not rel_spec:
        return {
            "executed": False,
            "passed": True,
            "status": "SKIPPED_NO_SPEC",
            "drift": "NO_CHANGE",
            "exit_code": 0,
        }

    base_show = _run_cmd(
        ["git", "show", f"{baseline_ref}:{rel_spec}"], cwd=repo_root
    )
    curr_file = worktree_dir / rel_spec
    if base_show.returncode == 0 and not curr_file.is_file():
        return {
            "executed": True,
            "passed": False,
            "status": "CONTRACT_DELETED",
            "drift": "STRUCTURAL_ADJUST",
            "exit_code": 1,
            "output_tail": f"Candidate deleted baseline CLI spec '{rel_spec}'",
        }
    if base_show.returncode != 0:
        return {
            "executed": False,
            "passed": True,
            "status": "SKIPPED_MISSING_BASELINE_SPEC",
            "drift": "NO_CHANGE",
            "exit_code": 0,
        }

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", encoding="utf-8", delete=True
    ) as tmp_base:
        tmp_base.write(base_show.stdout)
        tmp_base.flush()
        cmd = [
            sys.executable,
            str(linter_script),
            "--baseline",
            tmp_base.name,
            "--current",
            str(curr_file),
        ]
        proc = _run_cmd(cmd, cwd=worktree_dir, timeout=timeout)
        return _parse_linter_result(proc, command=f"lint_cli.py --baseline {baseline_ref}:{rel_spec} --current {rel_spec}")


def _parse_linter_result(
    proc: subprocess.CompletedProcess, command: str
) -> Dict[str, Any]:
    """Interprets CLI linter exit code and output into drift classification."""
    combined = f"{proc.stdout}\n{proc.stderr}"
    if proc.returncode == 0:
        drift = "MINOR_UPDATE" if "MINOR_UPDATE" in combined else "NO_CHANGE"
        return {
            "executed": True,
            "passed": True,
            "status": "CLEAN" if drift == "NO_CHANGE" else "NON_BREAKING_DRIFT",
            "drift": drift,
            "exit_code": proc.returncode,
            "command": command,
            "output_tail": _tail(combined),
        }

    return {
        "executed": True,
        "passed": False,
        "status": "BREAKING_DRIFT" if proc.returncode == 1 else "LINTER_ERROR",
        "drift": "STRUCTURAL_ADJUST",
        "exit_code": proc.returncode,
        "command": command,
        "output_tail": _tail(combined),
    }


def _build_design_tradeoffs(
    candidate: Dict[str, Any],
) -> Dict[str, Any]:
    """Builds deterministic design tradeoff notes from measured candidate metrics."""
    strengths: List[str] = []
    risks: List[str] = []

    if candidate.get("contract_test_passed"):
        strengths.append("Passed observable contract tests")
    else:
        risks.append("Failed observable contract tests")

    linter = candidate.get("cli_linter", {})
    if linter.get("executed"):
        if linter.get("passed"):
            strengths.append(f"Passed CLI linter ({linter.get('status', 'CLEAN')})")
        else:
            risks.append(f"Failed CLI linter ({linter.get('status', 'BREAKING_DRIFT')})")

    drift = candidate.get("drift", "NO_CHANGE")
    if drift == "NO_CHANGE":
        strengths.append("Zero architectural drift (NO_CHANGE)")
    elif drift == "MINOR_UPDATE":
        risks.append("Non-breaking drift detected (MINOR_UPDATE)")
    else:
        risks.append("Breaking architectural drift (STRUCTURAL_ADJUST)")

    diff_lines = candidate.get("diff_lines", 0)
    kiss = candidate.get("kiss", {})
    files_changed = kiss.get("files_changed", 0)
    new_files = kiss.get("new_files", 0)
    max_func_lines = kiss.get("max_function_lines", 0)

    if diff_lines <= 60:
        strengths.append(f"Small diff footprint ({diff_lines} lines)")
    elif diff_lines > 150:
        risks.append(f"Large diff footprint ({diff_lines} lines across {files_changed} file(s))")

    if new_files > 0:
        risks.append(f"Adds {new_files} new file(s)")
    if max_func_lines > 50:
        risks.append(f"Contains long function ({max_func_lines} lines)")
    elif 0 < max_func_lines <= 35:
        strengths.append(f"Compact functions (max {max_func_lines} lines)")

    return {
        "strengths": strengths,
        "risks": risks,
        "drift_classification": drift,
    }


def evaluate_candidate(
    branch_name: str,
    test_command: str = "make test",
    baseline_ref: str = "main",
    repo_root: Optional[Path] = None,
    lint_command: Optional[str] = None,
    cli_spec_path: Optional[str] = None,
    baseline_cli_spec: Optional[Path] = None,
    current_cli_spec: Optional[Path] = None,
    timeout: int = 120,
) -> Dict[str, Any]:
    """Evaluates a single candidate branch with real test & linter execution."""
    root = repo_root or REPO_ROOT

    if not _is_safe_git_ref(branch_name) or not _is_safe_git_ref(baseline_ref):
        return {
            "branch": branch_name,
            "contract_test_passed": False,
            "cli_linter_passed": False,
            "diff_lines": 999999,
            "drift": "STRUCTURAL_ADJUST",
            "error": "Invalid git ref: ref must not be empty, start with '-', or contain whitespace",
        }

    chk = _run_cmd(["git", "rev-parse", "--verify", "--end-of-options", branch_name], cwd=root)
    if chk.returncode != 0:
        return {
            "branch": branch_name,
            "contract_test_passed": False,
            "cli_linter_passed": False,
            "diff_lines": 999999,
            "drift": "STRUCTURAL_ADJUST",
            "error": f"Branch '{branch_name}' not found",
        }

    diff_stats = _collect_diff_stats(root, baseline_ref, branch_name)
    tmp_base = Path(tempfile.mkdtemp(prefix="arbiter_wt_"))
    worktree_dir = tmp_base / "candidate"

    try:
        wt_add = _run_cmd(
            ["git", "worktree", "add", "--detach", str(worktree_dir), branch_name],
            cwd=root,
        )
        if wt_add.returncode != 0:
            return {
                "branch": branch_name,
                "contract_test_passed": False,
                "cli_linter_passed": False,
                "diff_lines": diff_stats["lines"],
                "drift": "STRUCTURAL_ADJUST",
                "error": f"Failed to create worktree: {_tail(wt_add.stderr)}",
            }

        test_proc = _run_cmd(test_command, cwd=worktree_dir, shell=True, timeout=timeout)
        contract_passed = test_proc.returncode == 0

        linter_result = _run_cli_linter(
            repo_root=root,
            worktree_dir=worktree_dir,
            baseline_ref=baseline_ref,
            lint_command=lint_command,
            cli_spec_path=cli_spec_path,
            baseline_cli_spec=baseline_cli_spec,
            current_cli_spec=current_cli_spec,
            timeout=timeout,
        )

        complexity = _analyze_python_complexity(
            worktree_dir, diff_stats["changed_files"]
        )
        kiss = _compute_kiss_metrics(diff_stats, complexity)
        drift = linter_result.get("drift", "NO_CHANGE")

        candidate: Dict[str, Any] = {
            "branch": branch_name,
            "contract_test_passed": contract_passed,
            "test_command": test_command,
            "test_exit_code": test_proc.returncode,
            "cli_linter_passed": linter_result["passed"],
            "cli_linter": linter_result,
            "diff_lines": diff_stats["lines"],
            "diff": {
                "lines": diff_stats["lines"],
                "files_changed": diff_stats["files_changed"],
                "insertions": diff_stats["insertions"],
                "deletions": diff_stats["deletions"],
                "new_files": diff_stats["new_files"],
            },
            "kiss": kiss,
            "drift": drift,
        }
        if not contract_passed:
            candidate["test_output_tail"] = _tail(
                f"{test_proc.stdout}\n{test_proc.stderr}"
            )

        candidate["design_tradeoffs"] = _build_design_tradeoffs(candidate)
        return candidate
    finally:
        _run_cmd(["git", "worktree", "remove", "--force", str(worktree_dir)], cwd=root)
        shutil.rmtree(tmp_base, ignore_errors=True)


def _floor_gate_reasons(candidate: Dict[str, Any]) -> List[str]:
    """Returns exclusion reasons if candidate fails the Floor Gate."""
    reasons: List[str] = []
    if not candidate.get("contract_test_passed"):
        reasons.append("contract_test_failed")
    if not candidate.get("cli_linter_passed", True):
        reasons.append("cli_linter_failed")
    if candidate.get("drift") == "STRUCTURAL_ADJUST":
        reasons.append("structural_adjust_drift")
    return reasons


def _normalize_candidate(candidate: Dict[str, Any]) -> Dict[str, Any]:
    """Ensures pre-evaluated (--json) candidates have KISS and tradeoff fields."""
    norm = dict(candidate)
    if "kiss" not in norm:
        diff_stats = norm.get(
            "diff",
            {
                "lines": norm.get("diff_lines", 0),
                "files_changed": 0,
                "new_files": 0,
            },
        )
        norm["kiss"] = _compute_kiss_metrics(diff_stats)
    if "design_tradeoffs" not in norm:
        norm["design_tradeoffs"] = _build_design_tradeoffs(norm)
    return norm


def arbitrate(candidates: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Applies Floor Gate and ranks passing candidates in Arena comparison JSON."""
    normalized = [_normalize_candidate(c) for c in candidates]
    valid: List[Dict[str, Any]] = []
    excluded: List[Dict[str, Any]] = []

    for cand in normalized:
        reasons = _floor_gate_reasons(cand)
        if reasons:
            excluded.append({"branch": cand.get("branch"), "reasons": reasons})
        else:
            valid.append(cand)

    floor_gate = {
        "passed": [c["branch"] for c in valid],
        "excluded": excluded,
    }

    if not valid:
        return {
            "status": "ALL_FAILED",
            "winner": None,
            "reason": "No candidates passed the Floor Gate (contract tests, CLI linter, and drift guardrails).",
            "floor_gate": floor_gate,
            "arena": {
                "ranking_policy": "1. drift (NO_CHANGE < MINOR_UPDATE), 2. diff_lines (asc), 3. kiss_score (desc)",
                "comparisons": [],
            },
            "all_candidates": normalized,
        }

    def rank_key(c: Dict[str, Any]) -> Tuple[int, int, float]:
        drift_score = 0 if c.get("drift") == "NO_CHANGE" else 1
        kiss_score = float(c.get("kiss", {}).get("score", 0.0))
        return (drift_score, int(c.get("diff_lines", 999999)), -kiss_score)

    ranked = sorted(valid, key=rank_key)
    winner = ranked[0]

    comparisons = [
        {
            "rank": idx,
            "branch": c["branch"],
            "drift": c.get("drift", "NO_CHANGE"),
            "diff": c.get(
                "diff",
                {"lines": c.get("diff_lines", 0)},
            ),
            "kiss": c["kiss"],
            "design_tradeoffs": c["design_tradeoffs"],
        }
        for idx, c in enumerate(ranked, start=1)
    ]

    return {
        "status": "ARBITRATION_SUCCESS",
        "winner": winner["branch"],
        "diff_lines": winner["diff_lines"],
        "drift": winner["drift"],
        "floor_gate": floor_gate,
        "arena": {
            "ranking_policy": "1. drift (NO_CHANGE < MINOR_UPDATE), 2. diff_lines (asc), 3. kiss_score (desc)",
            "comparisons": comparisons,
        },
        "all_candidates": normalized,
    }


def _load_candidates_json(json_path: Path) -> List[Dict[str, Any]]:
    """Loads and validates pre-evaluated candidate results from a JSON file."""
    try:
        raw_text = json_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError(f"Failed to read JSON file '{json_path}': {exc}") from exc

    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in '{json_path}': {exc}") from exc

    if not isinstance(data, list):
        raise ValueError(f"Expected JSON array of candidates in '{json_path}', got {type(data).__name__}")

    for idx, item in enumerate(data):
        if not isinstance(item, dict):
            raise ValueError(
                f"Candidate entry at index {idx} in '{json_path}' must be an object, got {type(item).__name__}"
            )
        if not isinstance(item.get("branch"), str) or not item["branch"].strip():
            raise ValueError(
                f"Candidate entry at index {idx} in '{json_path}' is missing a valid string 'branch'"
            )
    return data


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Automated Arbiter & Arena for Competitive Spikes"
    )
    parser.add_argument(
        "--candidates", help="Comma-separated list of candidate branch names"
    )
    parser.add_argument(
        "--json",
        help="Path to JSON file containing pre-evaluated candidate results",
    )
    parser.add_argument(
        "--test-command",
        default="make test",
        help="Contract test command to execute in each candidate worktree",
    )
    parser.add_argument(
        "--baseline",
        default="main",
        help="Baseline git ref to diff and lint against",
    )
    parser.add_argument(
        "--lint-command",
        default=None,
        help="Optional CLI linter command to execute in each candidate worktree",
    )
    parser.add_argument(
        "--cli-spec",
        default=None,
        help="Relative path to CLI spec JSON to lint against baseline ref",
    )
    parser.add_argument(
        "--baseline-cli-spec",
        default=None,
        help="Path to baseline CLI spec JSON file",
    )
    parser.add_argument(
        "--current-cli-spec",
        default=None,
        help="Path to candidate CLI spec JSON file (relative to worktree or absolute)",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Optional output file path for Arena comparison JSON",
    )
    args = parser.parse_args()

    if args.json:
        try:
            candidates = _load_candidates_json(Path(args.json))
        except ValueError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            sys.exit(2)
    elif args.candidates:
        branches = [b.strip() for b in args.candidates.split(",") if b.strip()]
        base_spec = Path(args.baseline_cli_spec) if args.baseline_cli_spec else None
        curr_spec = Path(args.current_cli_spec) if args.current_cli_spec else None
        candidates = [
            evaluate_candidate(
                b,
                test_command=args.test_command,
                baseline_ref=args.baseline,
                lint_command=args.lint_command,
                cli_spec_path=args.cli_spec,
                baseline_cli_spec=base_spec,
                current_cli_spec=curr_spec,
            )
            for b in branches
        ]
    else:
        print("Error: Specify either --candidates or --json", file=sys.stderr)
        sys.exit(1)

    result = arbitrate(candidates)
    rendered = json.dumps(result, indent=2)
    if args.output:
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    if result["status"] != "ARBITRATION_SUCCESS":
        sys.exit(1)


if __name__ == "__main__":
    main()
