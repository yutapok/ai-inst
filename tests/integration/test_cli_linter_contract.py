#!/usr/bin/env python3
"""
Why:
    Ensure `tools/cli_linter/lint_cli.py` accurately classifies CLI surface
    contract drift: breaking removals or type mutations must fail with exit
    code 1, while compatible optional additions must pass with exit code 0.

How:
    Generate baseline, breaking, compatible, and nested-subcommand CLI spec
    JSON files in a temporary directory and invoke `lint_cli.py` via subprocess,
    asserting exit codes and diagnostic messages and emitting `[OBS]` outputs.

State Table:
    | State / Scenario | Input / Condition | Expected Observable Result |
    |---|---|---|
    | SCN-006a / BREAKING_FLAG_REMOVAL | `--baseline` has `--env`, `--current` removes `--env` | Exit 1; stdout reports `Flag removed: '--env'` |
    | SCN-006b / COMPATIBLE_EXTENSION | `--current` adds optional `--dry-run` | Exit 0; stdout reports `New optional flag added: '--dry-run' (Compatible)` |
    | SCN-006c / NESTED_SCHEMA_DRIFT | Nested `cluster node` removes `--zone`, drops `status`, mutates `id` string->number | Exit 1; stdout pinpoints all 3 `[cluster node]` breaking changes |
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from contract_test_utils import ContractTestCase, REPO_ROOT  # noqa: E402


class CliLinterContractTests(ContractTestCase):
    def test_cli_linter_detects_breaking_drift(self) -> None:
        self.report_scenario(
            scenario_id="SCN-006-CLI-LINTER-DRIFT",
            command="python3 tools/cli_linter/lint_cli.py --baseline <base> --current <curr>",
            packages=["tools/cli_linter/lint_cli.py"],
            given="Baseline CLI specification vs breaking and compatible modifications",
            when="Running tools/cli_linter/lint_cli.py across breaking and non-breaking variations",
            then="Breaking drift exits with code 1 with explicit flag/schema messages; compatible extension exits with code 0",
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            base_file = Path(tmpdir) / "baseline.json"
            curr_broken = Path(tmpdir) / "broken.json"
            curr_compat = Path(tmpdir) / "compat.json"

            base_file.write_text(
                '{"name": "mycli", "flags": {"--env": {"required": false, "default": "dev"}}, "subcommands": {"deploy": {"flags": {"--force": {"required": false}}}}}',
                encoding="utf-8",
            )
            curr_broken.write_text(
                '{"name": "mycli", "flags": {}, "subcommands": {"deploy": {"flags": {"--force": {"required": false}}}}}',
                encoding="utf-8",
            )
            curr_compat.write_text(
                '{"name": "mycli", "flags": {"--env": {"required": false, "default": "dev"}, "--dry-run": {"required": false}}, "subcommands": {"deploy": {"flags": {"--force": {"required": false}}}}}',
                encoding="utf-8",
            )

            proc_fail = subprocess.run(
                ["python3", "tools/cli_linter/lint_cli.py", "--baseline", str(base_file), "--current", str(curr_broken)],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_fail.returncode, 1)
            self.assertIn("Flag removed: '--env'", proc_fail.stdout)
            self.observe(
                "SCN-006a/BREAKING_FLAG_REMOVAL",
                "lint_cli.py --baseline base.json --current broken.json",
                f"exit={proc_fail.returncode}, detected=\"Flag removed: '--env'\"",
            )

            proc_pass = subprocess.run(
                ["python3", "tools/cli_linter/lint_cli.py", "--baseline", str(base_file), "--current", str(curr_compat)],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_pass.returncode, 0)
            self.assertIn("New optional flag added: '--dry-run' (Compatible)", proc_pass.stdout)
            self.observe(
                "SCN-006b/COMPATIBLE_EXTENSION",
                "lint_cli.py --baseline base.json --current compat.json",
                f"exit={proc_pass.returncode}, detected=\"New optional flag added: '--dry-run' (Compatible)\"",
            )

            base_nested = Path(tmpdir) / "base_nested.json"
            curr_nested_broken = Path(tmpdir) / "curr_nested_broken.json"

            base_nested.write_text(
                json.dumps(
                    {
                        "name": "mycli",
                        "subcommands": {
                            "cluster": {
                                "subcommands": {
                                    "node": {
                                        "flags": {"--zone": {"required": True}},
                                        "output_schema": {
                                            "type": "object",
                                            "properties": {
                                                "id": {"type": "string"},
                                                "status": {"type": "string"},
                                            },
                                        },
                                    }
                                }
                            }
                        },
                    }
                ),
                encoding="utf-8",
            )

            curr_nested_broken.write_text(
                json.dumps(
                    {
                        "name": "mycli",
                        "subcommands": {
                            "cluster": {
                                "subcommands": {
                                    "node": {
                                        "flags": {},
                                        "output_schema": {
                                            "type": "object",
                                            "properties": {
                                                "id": {"type": "number"},
                                            },
                                        },
                                    }
                                }
                            }
                        },
                    }
                ),
                encoding="utf-8",
            )

            proc_nested = subprocess.run(
                ["python3", "tools/cli_linter/lint_cli.py", "--baseline", str(base_nested), "--current", str(curr_nested_broken)],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_nested.returncode, 1)
            self.assertIn("[cluster node] Flag removed: '--zone'", proc_nested.stdout)
            self.assertIn("[cluster node] output_schema property removed: 'status'", proc_nested.stdout)
            self.assertIn("[cluster node] output_schema property 'id' type changed from 'string' to 'number'", proc_nested.stdout)
            self.observe(
                "SCN-006c/NESTED_SCHEMA_DRIFT",
                "lint_cli.py --baseline base_nested.json --current curr_nested_broken.json",
                f"exit={proc_nested.returncode}, detected 3 [cluster node] breaking diffs (--zone removed, status removed, id string->number)",
            )

    def test_non_dict_root_json_returns_exit_2(self) -> None:
        self.report_scenario(
            scenario_id="SCN-006d-NON-DICT-JSON",
            command="python3 tools/cli_linter/lint_cli.py --baseline <non-dict> --current <valid>",
            packages=["tools/cli_linter/lint_cli.py"],
            given="Root JSON specification that is an array, string, number, or null instead of an object",
            when="Running lint_cli.py with non-dict JSON input",
            then="Exits cleanly with code 2 and error message on stderr without AttributeError",
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            valid = Path(tmpdir) / "valid.json"
            valid.write_text('{"name": "mycli"}', encoding="utf-8")

            for idx, payload in enumerate(["[]", '"hello"', "123", "null"]):
                bad = Path(tmpdir) / f"bad_{idx}.json"
                bad.write_text(payload, encoding="utf-8")
                for base_arg, curr_arg in ((bad, valid), (valid, bad)):
                    proc = subprocess.run(
                        ["python3", "tools/cli_linter/lint_cli.py", "--baseline", str(base_arg), "--current", str(curr_arg)],
                        cwd=REPO_ROOT,
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertEqual(proc.returncode, 2, f"Expected exit 2 for {payload}: {proc.stderr}")
                    self.assertNotIn("AttributeError", proc.stderr)
                    self.assertIn("must be a JSON object", proc.stderr)

            self.observe(
                "SCN-006d/NON_DICT_JSON_EXIT_2",
                "lint_cli.py with root list/str/int/null JSON",
                "All cases exited cleanly with code 2 and no AttributeError",
            )

    def test_flag_type_enum_and_schema_array_required_type_drift(self) -> None:
        self.report_scenario(
            scenario_id="SCN-006e-EXTENDED-SCHEMA-DRIFT",
            command="python3 tools/cli_linter/lint_cli.py --baseline <base> --current <curr>",
            packages=["tools/cli_linter/lint_cli.py"],
            given="Specs with flag type/enum changes and array items / required / type removals in output_schema",
            when="Running lint_cli.py against modified spec",
            then="Detects all breaking changes and exits with code 1",
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            base_file = Path(tmpdir) / "base.json"
            curr_file = Path(tmpdir) / "curr.json"

            base_spec = {
                "name": "mycli",
                "flags": {
                    "--count": {"type": "integer", "required": False},
                    "--format": {"type": "string", "enum": ["json", "yaml"], "required": False},
                },
                "subcommands": {
                    "list": {
                        "output_schema": {
                            "type": "object",
                            "required": ["items", "total"],
                            "properties": {
                                "total": {"type": "integer"},
                                "items": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "required": ["id"],
                                        "properties": {
                                            "id": {"type": "string"},
                                            "name": {"type": "string"},
                                        },
                                    },
                                },
                            },
                        }
                    }
                },
            }
            curr_spec = {
                "name": "mycli",
                "flags": {
                    "--count": {"type": "string", "required": False},
                    "--format": {"type": "string", "enum": ["json"], "required": False},
                },
                "subcommands": {
                    "list": {
                        "output_schema": {
                            "type": "object",
                            "required": ["items"],
                            "properties": {
                                "total": {},
                                "items": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "required": ["id"],
                                        "properties": {
                                            "id": {"type": "string"},
                                        },
                                    },
                                },
                            },
                        }
                    }
                },
            }
            base_file.write_text(json.dumps(base_spec), encoding="utf-8")
            curr_file.write_text(json.dumps(curr_spec), encoding="utf-8")

            proc = subprocess.run(
                ["python3", "tools/cli_linter/lint_cli.py", "--baseline", str(base_file), "--current", str(curr_file)],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 1, proc.stdout)
            self.assertIn("Flag '--count' type changed from 'integer' to 'string'", proc.stdout)
            self.assertIn("Flag '--format' enum values removed: ['yaml']", proc.stdout)
            self.assertIn("[list] output_schema required field(s) removed: ['total']", proc.stdout)
            self.assertIn("[list] output_schema property 'total' type removed (was 'integer')", proc.stdout)
            self.assertIn("[list.items[]] output_schema property removed: 'name'", proc.stdout)
            self.observe(
                "SCN-006e/EXTENDED_SCHEMA_DRIFT",
                "lint_cli.py --baseline base.json --current curr.json",
                f"exit={proc.returncode}, detected flag type/enum, required removal, type removal, and array items property removal",
            )


if __name__ == "__main__":
    unittest.main()
