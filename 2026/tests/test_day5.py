import contextlib
import importlib.util
import io
import itertools
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import ModuleType
import unittest


MODULE_PATH = Path(__file__).resolve().parents[1] / "day5.py"
day5 = ModuleType("aoc_2026_day5_missing")
if MODULE_PATH.is_file():
    SPEC = importlib.util.spec_from_file_location("aoc_2026_day5", MODULE_PATH)
    if SPEC is None or SPEC.loader is None:
        raise RuntimeError(f"could not load {MODULE_PATH}")
    day5 = importlib.util.module_from_spec(SPEC)
    SPEC.loader.exec_module(day5)

REQUIRED_API = ("parse_buttons", "apply_button", "reachable_values", "solve", "main")
API_READY = MODULE_PATH.is_file() and all(
    callable(getattr(day5, name, None)) for name in REQUIRED_API
)
requires_api = unittest.skipUnless(API_READY, "Day 5 solver API is not implemented")
PART2_API = ("apply_button_limited", "reachable_values_part2", "solve_part2")
PART2_API_READY = API_READY and all(
    callable(getattr(day5, name, None)) for name in PART2_API
)
requires_part2_api = unittest.skipUnless(
    PART2_API_READY, "Day 5 Part 2 solver API is not implemented"
)

PUBLIC_BUTTONS = "[9] [*9] [/2] [1->9] [oct] [bksp]"
PUBLIC_VALUES = {
    0,
    1,
    2,
    4,
    5,
    8,
    9,
    11,
    13,
    36,
    40,
    49,
    81,
    89,
    99,
    119,
    121,
    143,
    729,
    819,
    891,
    999,
}


def oracle_apply(value: int, button: str) -> int:
    """Directly model valid test buttons without calling the solution API."""
    operation = button[1:-1]
    if operation == "oct":
        return int(format(value, "o"))
    if operation == "bksp":
        return int(str(value)[:-1] or "0")
    if operation.startswith("*"):
        return value * int(operation[1:])
    if operation.startswith("/"):
        return value // int(operation[1:])
    if "->" in operation:
        old, new = operation.split("->")
        return int(str(value).replace(old, new).lstrip("0") or "0")
    return int(str(value) + operation) if value else int(operation)


def sequence_oracle(buttons: tuple[str, ...], presses: int) -> set[int]:
    values = {0}
    for depth in range(1, presses + 1):
        for sequence in itertools.product(buttons, repeat=depth):
            value = 0
            for button in sequence:
                value = oracle_apply(value, button)
            values.add(value)
    return values


def part2_graph_oracle(buttons: tuple[str, ...]) -> set[int]:
    """Build the complete limited-display graph and traverse it independently."""
    edges = {}
    for value in range(10_000):
        destinations = []
        for button in buttons:
            result = oracle_apply(value, button)
            destinations.append(result if result <= 9_999 else value)
        edges[value] = tuple(destinations)

    reachable = set()
    pending = [0]
    while pending:
        value = pending.pop()
        if value in reachable:
            continue
        reachable.add(value)
        pending.extend(edges[value])
    return reachable


class ApiContractTests(unittest.TestCase):
    def test_required_api_is_available(self):
        missing = [
            name for name in REQUIRED_API if not callable(getattr(day5, name, None))
        ]
        self.assertTrue(
            MODULE_PATH.is_file() and not missing,
            f"missing solver module or APIs: {', '.join(missing)}",
        )

    def test_part2_required_api_is_available(self):
        missing = [name for name in PART2_API if not callable(getattr(day5, name, None))]
        self.assertTrue(not missing, f"missing Part 2 APIs: {', '.join(missing)}")


@requires_api
class ParseButtonsTests(unittest.TestCase):
    def test_parses_public_buttons_as_an_immutable_tuple(self):
        self.assertEqual(
            day5.parse_buttons(PUBLIC_BUTTONS),
            ("[9]", "[*9]", "[/2]", "[1->9]", "[oct]", "[bksp]"),
        )

    def test_accepts_general_ascii_whitespace_and_crlf(self):
        text = "\t[123]  [*0]\r\n[/12]\v[10->007]\f"
        self.assertEqual(
            day5.parse_buttons(text),
            ("[123]", "[*0]", "[/12]", "[10->007]"),
        )

    def test_empty_or_whitespace_input_has_no_buttons(self):
        for text in ("", " ", "\t\r\n"):
            with self.subTest(text=text):
                self.assertEqual(day5.parse_buttons(text), ())

    def test_rejects_malformed_or_unsupported_tokens(self):
        invalid = (
            "9",
            "[9",
            "9]",
            "[]",
            "[hex]",
            "[+1]",
            "[-1]",
            "[1.0]",
            "[*-2]",
            "[/0]",
            "[/00]",
            "[/+2]",
            "[->1]",
            "[1->]",
            "[1->2->3]",
            "[١]",
            "[*١]",
            "[١->2]",
            "[1->٢]",
            "[1][2]",
            "[1]junk",
            "junk[1]",
        )
        for text in invalid:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    day5.parse_buttons(text)


@requires_api
class ApplyButtonTests(unittest.TestCase):
    def test_public_transitions(self):
        transitions = (
            (0, "[3]", 3),
            (3, "[3]", 33),
            (123, "[*11]", 1353),
            (118, "[/7]", 16),
            (16, "[/7]", 2),
            (101, "[1->8]", 808),
            (0, "[0->8]", 8),
            (123, "[oct]", 173),
            (173, "[oct]", 255),
            (26, "[bksp]", 2),
            (2, "[bksp]", 0),
            (0, "[bksp]", 0),
        )
        for value, button, expected in transitions:
            with self.subTest(value=value, button=button):
                self.assertEqual(day5.apply_button(value, button), expected)

    def test_append_supports_multiple_digits_and_replaces_zero_display(self):
        self.assertEqual(day5.apply_button(0, "[123]"), 123)
        self.assertEqual(day5.apply_button(45, "[123]"), 45123)
        self.assertEqual(day5.apply_button(0, "[000]"), 0)

    def test_arithmetic_supports_zero_multiplication_and_floor_division(self):
        self.assertEqual(day5.apply_button(987, "[*0]"), 0)
        self.assertEqual(day5.apply_button(20, "[/6]"), 3)

    def test_replacement_is_simultaneous_and_normalizes_canonical_zero(self):
        examples = (
            (1, "[1->11]", 11),
            (111, "[11->2]", 21),
            (1001, "[1->0]", 0),
            (1002, "[1->0]", 2),
            (0, "[0->000]", 0),
        )
        for value, button, expected in examples:
            with self.subTest(value=value, button=button):
                self.assertEqual(day5.apply_button(value, button), expected)

    def test_octal_digits_are_reinterpreted_as_a_decimal_integer(self):
        self.assertEqual(day5.apply_button(8, "[oct]"), 10)
        self.assertEqual(day5.apply_button(64, "[oct]"), 100)
        self.assertEqual(day5.apply_button(0, "[oct]"), 0)

    def test_rejects_negative_or_noninteger_values(self):
        for value in (-1, 1.5, "1", True, None):
            with self.subTest(value=value):
                with self.assertRaises((TypeError, ValueError)):
                    day5.apply_button(value, "[1]")

    def test_rejects_every_malformed_button_form(self):
        for button in ("1", "[]", "[/0]", "[+1]", "[١]", "[hex]", "[1][2]"):
            with self.subTest(button=button):
                with self.assertRaises((TypeError, ValueError)):
                    day5.apply_button(0, button)

    def test_part1_operations_remain_unbounded(self):
        self.assertEqual(day5.apply_button(8192, "[*2]"), 16384)
        self.assertIn(999999, day5.reachable_values("[99]", presses=3))


@requires_part2_api
class ApplyButtonLimitedTests(unittest.TestCase):
    def test_accepts_results_at_the_four_digit_boundary(self):
        self.assertEqual(day5.apply_button_limited(99, "[99]"), 9999)
        self.assertEqual(day5.apply_button_limited(9999, "[*1]"), 9999)

    def test_overflowing_operations_leave_the_display_unchanged(self):
        examples = (
            (999, "[99]"),
            (8192, "[*2]"),
            (4096, "[oct]"),
            (999, "[9->99]"),
        )
        for value, button in examples:
            with self.subTest(value=value, button=button):
                self.assertEqual(day5.apply_button_limited(value, button), value)

    def test_oct_conversion_honors_the_display_boundary(self):
        self.assertEqual(day5.apply_button_limited(4095, "[oct]"), 7777)
        self.assertEqual(day5.apply_button_limited(4096, "[oct]"), 4096)

    def test_replacement_is_normalized_before_the_limit_is_checked(self):
        self.assertEqual(day5.apply_button_limited(99, "[9->99]"), 9999)
        self.assertEqual(day5.apply_button_limited(999, "[9->99]"), 999)
        self.assertEqual(day5.apply_button_limited(1000, "[1->00000]"), 0)

    def test_rejects_values_outside_the_four_digit_display(self):
        for value in (-1, 10000, 1.5, "1", True, None):
            with self.subTest(value=value):
                with self.assertRaises((TypeError, ValueError)):
                    day5.apply_button_limited(value, "[1]")


@requires_api
class ReachabilityTests(unittest.TestCase):
    def test_public_sample_exact_values(self):
        self.assertEqual(day5.reachable_values(PUBLIC_BUTTONS), PUBLIC_VALUES)

    def test_counts_at_most_the_limit_including_no_press(self):
        self.assertEqual(day5.reachable_values("[1]", presses=0), {0})
        self.assertEqual(day5.reachable_values("[1]", presses=1), {0, 1})
        self.assertEqual(day5.reachable_values("[1]", presses=2), {0, 1, 11})
        self.assertEqual(day5.reachable_values("[1]", presses=3), {0, 1, 11, 111})

    def test_duplicate_and_noop_buttons_do_not_duplicate_values(self):
        self.assertEqual(day5.reachable_values("[0] [0] [bksp]", 3), {0})

    def test_does_not_prune_large_reachable_values(self):
        digits = "98765432101234567890"
        expected = int(digits * 3)
        self.assertIn(expected, day5.reachable_values(f"[{digits}]", 3))

    def test_matches_independent_sequence_oracle_for_small_button_sets(self):
        button_sets = (
            ("[2]", "[*3]"),
            ("[10]", "[/2]", "[bksp]"),
            ("[1]", "[1->11]", "[oct]"),
            ("[0]", "[0->8]", "[*0]"),
        )
        for buttons in button_sets:
            text = " ".join(buttons)
            for presses in range(4):
                with self.subTest(buttons=buttons, presses=presses):
                    self.assertEqual(
                        day5.reachable_values(text, presses),
                        sequence_oracle(buttons, presses),
                    )

    def test_rejects_invalid_press_limits_including_bool(self):
        for presses in (-1, 1.5, "3", True, None):
            with self.subTest(presses=presses):
                with self.assertRaises((TypeError, ValueError)):
                    day5.reachable_values("[1]", presses)


@requires_part2_api
class Part2ReachabilityTests(unittest.TestCase):
    def test_pressing_is_unlimited_until_the_reachable_set_closes(self):
        self.assertEqual(day5.reachable_values_part2("[1]"), {0, 1, 11, 111, 1111})

    def test_4096_and_8192_overflow_example(self):
        values = day5.reachable_values_part2("[4096] [*2]")
        self.assertIn(4096, values)
        self.assertIn(8192, values)
        self.assertNotIn(16384, values)

    def test_empty_input_only_reaches_zero(self):
        for text in ("", " ", "\r\n\t"):
            with self.subTest(text=text):
                self.assertEqual(day5.reachable_values_part2(text), {0})

    def test_matches_independent_complete_graph_oracle(self):
        button_sets = (
            ("[1]",),
            ("[0->1]", "[*2]", "[/3]", "[bksp]"),
            ("[99]", "[9->99]", "[oct]"),
        )
        for buttons in button_sets:
            with self.subTest(buttons=buttons):
                self.assertEqual(
                    day5.reachable_values_part2(" ".join(buttons)),
                    part2_graph_oracle(buttons),
                )


@requires_api
class SolveTests(unittest.TestCase):
    def test_public_sample_sum(self):
        self.assertEqual(day5.solve(PUBLIC_BUTTONS), 4268)

    def test_empty_or_whitespace_input_returns_zero(self):
        for text in ("", " ", "\r\n\t"):
            with self.subTest(text=text):
                self.assertEqual(day5.solve(text), 0)

    def test_sums_distinct_values_not_paths(self):
        self.assertEqual(day5.solve("[0] [0] [bksp]"), 0)


@requires_part2_api
class SolvePart2Tests(unittest.TestCase):
    def test_public_sample_sum(self):
        self.assertEqual(day5.solve_part2(PUBLIC_BUTTONS), 35332647)

    def test_empty_or_whitespace_input_returns_zero(self):
        for text in ("", " ", "\r\n\t"):
            with self.subTest(text=text):
                self.assertEqual(day5.solve_part2(text), 0)


@requires_api
class CliTests(unittest.TestCase):
    def run_cli(
        self, script_path: Path, *arguments: str, cwd: Path | None = None
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(script_path), *arguments],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_import_has_no_cli_side_effects(self):
        command = (
            "import importlib.util; "
            f"p={str(MODULE_PATH)!r}; "
            "s=importlib.util.spec_from_file_location('day5_import_check', p); "
            "m=importlib.util.module_from_spec(s); "
            "s.loader.exec_module(m)"
        )
        with tempfile.TemporaryDirectory() as temporary_directory:
            result = subprocess.run(
                [sys.executable, "-c", command],
                cwd=temporary_directory,
                capture_output=True,
                text=True,
                check=False,
            )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "")

    def test_main_accepts_argv_prints_answer_and_returns_zero(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "sample.txt"
            input_path.write_text(PUBLIC_BUTTONS, encoding="utf-8")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                result = day5.main([str(input_path)])

        self.assertEqual(result, 0)
        self.assertEqual(stdout.getvalue(), "Part 1: 4268\n")
        self.assertEqual(stderr.getvalue(), "")

    @requires_part2_api
    def test_main_accepts_part2_argv_prints_answer_and_returns_zero(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "sample.txt"
            input_path.write_text(PUBLIC_BUTTONS, encoding="utf-8")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                result = day5.main(["--part", "2", str(input_path)])

        self.assertEqual(result, 0)
        self.assertEqual(stdout.getvalue(), "Part 2: 35332647\n")
        self.assertEqual(stderr.getvalue(), "")

    def test_reads_explicit_input_path(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "sample.txt"
            input_path.write_text("[1]\n", encoding="utf-8")
            result = self.run_cli(MODULE_PATH, str(input_path))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Part 1: 123\n")
        self.assertEqual(result.stderr, "")

    @requires_part2_api
    def test_part2_reads_explicit_input_path(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            input_path = root / "sample.txt"
            unrelated_directory = root / "elsewhere"
            unrelated_directory.mkdir()
            input_path.write_text("[1]\n", encoding="utf-8")
            result = self.run_cli(
                MODULE_PATH, "--part", "2", str(input_path), cwd=unrelated_directory
            )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Part 2: 1234\n")
        self.assertEqual(result.stderr, "")

    def test_default_input_is_relative_to_script_not_working_directory(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            script_directory = root / "script"
            resource_directory = script_directory / "resources"
            unrelated_directory = root / "elsewhere"
            resource_directory.mkdir(parents=True)
            unrelated_directory.mkdir()
            copied_script = script_directory / "day5.py"
            shutil.copyfile(MODULE_PATH, copied_script)
            (resource_directory / "day5_input.txt").write_text("[1]", encoding="utf-8")
            result = self.run_cli(copied_script, cwd=unrelated_directory)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Part 1: 123\n")
        self.assertEqual(result.stderr, "")

    @requires_part2_api
    def test_part2_default_input_is_relative_to_script_not_working_directory(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            script_directory = root / "script"
            resource_directory = script_directory / "resources"
            unrelated_directory = root / "elsewhere"
            resource_directory.mkdir(parents=True)
            unrelated_directory.mkdir()
            copied_script = script_directory / "day5.py"
            shutil.copyfile(MODULE_PATH, copied_script)
            (resource_directory / "day5_input.txt").write_text("[1]", encoding="utf-8")
            result = self.run_cli(copied_script, "--part", "2", cwd=unrelated_directory)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Part 2: 1234\n")
        self.assertEqual(result.stderr, "")

    def test_reports_missing_input_file_as_clean_argparse_error(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            missing_path = Path(temporary_directory) / "missing.txt"
            result = self.run_cli(MODULE_PATH, str(missing_path))

        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("error:", result.stderr.lower())
        self.assertIn("missing.txt", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_reports_invalid_buttons_as_clean_argparse_error(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "invalid.txt"
            input_path.write_text("[/0]", encoding="utf-8")
            result = self.run_cli(MODULE_PATH, str(input_path))

        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("error:", result.stderr.lower())
        self.assertIn("invalid", result.stderr.lower())
        self.assertNotIn("Traceback", result.stderr)

    def test_rejects_unexpected_arguments_with_argparse(self):
        result = self.run_cli(MODULE_PATH, "one.txt", "two.txt")

        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("error:", result.stderr.lower())
        self.assertIn("unrecognized arguments", result.stderr.lower())
        self.assertNotIn("Traceback", result.stderr)

    @requires_part2_api
    def test_rejects_invalid_part_with_argparse(self):
        result = self.run_cli(MODULE_PATH, "--part", "3")

        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("error:", result.stderr.lower())
        self.assertIn("invalid choice", result.stderr.lower())
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
