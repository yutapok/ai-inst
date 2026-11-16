#!/usr/bin/env python3
"""4-Platform Single-Source Sync Lever.

Generates and drift-checks rules and Core 7 skill files across:
  - .agent
  - .antigravity
  - .claude
  - .codex

Zero external dependencies (standard library only).
"""

import argparse
import difflib
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

CORE_7_SKILLS: Tuple[str, ...] = (
    "architecture",
    "dead-code-cleanup",
    "investigation",
    "pre-commit-leak-review",
    "review",
    "test-first",
    "tracer-bullet",
)

PLATFORM_DIRS: Tuple[str, ...] = (
    ".agent",
    ".antigravity",
    ".claude",
    ".codex",
)

# (template_relpath, target_relpath, platform_name)
RULE_TARGETS: Tuple[Tuple[str, str, str], ...] = (
    ("platforms/agent.md", ".agent/rules.md", "Antigravity"),
    ("platforms/antigravity.md", ".antigravity/ANTIGRAVITY.md", "Antigravity"),
    ("platforms/gemini.md", ".antigravity/GEMINI.md", "Antigravity"),
    ("platforms/claude.md", ".claude/CLAUDE.md", "Claude Code"),
    ("platforms/codex.md", ".codex/AGENTS.md", "Codex"),
)

INCLUDE_PATTERN = re.compile(r"^\{\{include:\s*([^\}]+?)\s*\}\}$", re.MULTILINE)


def _render_rule_template(
    template_path: Path, rules_root: Path, platform_name: str
) -> str:
    """Render a platform rule template by expanding includes and variables."""
    raw = template_path.read_text(encoding="utf-8")

    def _replace_include(match: re.Match) -> str:
        rel_inc = match.group(1).strip()
        inc_path = (rules_root / rel_inc).resolve()
        if not inc_path.is_file():
            raise FileNotFoundError(f"Included section not found: {inc_path}")
        return inc_path.read_text(encoding="utf-8").rstrip("\n")

    rendered = INCLUDE_PATTERN.sub(_replace_include, raw)
    rendered = rendered.replace("{{PLATFORM_NAME}}", platform_name)
    return rendered.rstrip("\n") + "\n"


def _render_skill_template(template_path: Path, platform_dir: str) -> str:
    """Render a Core 7 skill template for a specific platform directory."""
    raw = template_path.read_text(encoding="utf-8")
    rendered = raw.replace("{{PLATFORM_DIR}}", platform_dir)
    return rendered.rstrip("\n") + "\n"


def render_all(root: Path) -> Dict[Path, str]:
    """Render all 4-platform rules and Core 7 skill files from sources/."""
    sources_dir = root / "sources"
    rules_root = sources_dir / "rules"
    skills_root = sources_dir / "skills"

    if not sources_dir.is_dir():
        raise FileNotFoundError(f"Single-source directory not found: {sources_dir}")

    outputs: Dict[Path, str] = {}

    for tpl_rel, target_rel, platform_name in RULE_TARGETS:
        tpl_path = rules_root / tpl_rel
        outputs[root / target_rel] = _render_rule_template(
            tpl_path, rules_root, platform_name
        )

    for skill in CORE_7_SKILLS:
        skill_tpl = skills_root / skill / "SKILL.md"
        if not skill_tpl.is_file():
            raise FileNotFoundError(f"Skill source not found: {skill_tpl}")
        for platform_dir in PLATFORM_DIRS:
            target_path = root / platform_dir / "skills" / skill / "SKILL.md"
            outputs[target_path] = _render_skill_template(skill_tpl, platform_dir)

    return outputs


def check_sync(root: Path, show_diff: bool = True) -> int:
    """Verify all generated targets match files on disk.

    Returns 0 if all files are in sync, 1 if any file is missing or drifted.
    """
    expected = render_all(root)
    drifted: List[Path] = []

    for target_path in sorted(expected.keys()):
        expected_text = expected[target_path]
        rel = target_path.relative_to(root)
        if not target_path.is_file():
            drifted.append(target_path)
            print(f"DRIFT: {rel} (missing)", file=sys.stderr)
            continue

        actual_text = target_path.read_text(encoding="utf-8")
        if actual_text != expected_text:
            drifted.append(target_path)
            print(f"DRIFT: {rel} (out of sync)", file=sys.stderr)
            if show_diff:
                diff_lines = list(
                    difflib.unified_diff(
                        actual_text.splitlines(),
                        expected_text.splitlines(),
                        fromfile=f"a/{rel}",
                        tofile=f"b/{rel}",
                        lineterm="",
                    )
                )
                for line in diff_lines[:40]:
                    print(f"  {line}", file=sys.stderr)
                if len(diff_lines) > 40:
                    print(
                        f"  ... ({len(diff_lines) - 40} more diff lines)",
                        file=sys.stderr,
                    )

    total = len(expected)
    if drifted:
        print(
            f"FAIL: {len(drifted)}/{total} platform files are out of sync. "
            "Run 'python3 tools/sync/sync_platforms.py' to regenerate.",
            file=sys.stderr,
        )
        return 1

    print(f"OK: {total}/{total} platform files are in sync.")
    return 0


def write_sync(root: Path) -> int:
    """Generate and write all 4-platform rules and Core 7 skill files."""
    expected = render_all(root)
    updated = 0

    for target_path in sorted(expected.keys()):
        expected_text = expected[target_path]
        rel = target_path.relative_to(root)
        target_path.parent.mkdir(parents=True, exist_ok=True)

        current_text = (
            target_path.read_text(encoding="utf-8") if target_path.is_file() else None
        )
        if current_text != expected_text:
            target_path.write_text(expected_text, encoding="utf-8")
            updated += 1
            print(f"UPDATED: {rel}")

    total = len(expected)
    print(f"SYNC COMPLETE: {updated} updated, {total - updated} unchanged ({total} total).")
    return 0


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Sync or drift-check 4-platform (.agent, .antigravity, .claude, .codex) rules and Core 7 skills."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Check for drift without modifying files (exits 1 if out of sync, 0 if in sync).",
    )
    parser.add_argument(
        "--no-diff",
        action="store_true",
        help="Suppress unified diff output in --check mode.",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help="Repository root directory (defaults to repo root).",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    root = args.root.resolve()
    if args.check:
        return check_sync(root, show_diff=not args.no_diff)
    return write_sync(root)


if __name__ == "__main__":
    sys.exit(main())
