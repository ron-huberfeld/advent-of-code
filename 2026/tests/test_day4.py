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


MODULE_PATH = Path(__file__).resolve().parents[1] / "day4.py"
day4 = ModuleType("aoc_2026_day4_missing")
if MODULE_PATH.is_file():
    SPEC = importlib.util.spec_from_file_location("aoc_2026_day4", MODULE_PATH)
    if SPEC is None or SPEC.loader is None:
        raise RuntimeError(f"could not load {MODULE_PATH}")
    day4 = importlib.util.module_from_spec(SPEC)
    SPEC.loader.exec_module(day4)

REQUIRED_API = ("minimum_instructions", "solve", "main")
API_READY = MODULE_PATH.is_file() and all(
    callable(getattr(day4, name, None)) for name in REQUIRED_API
)
requires_api = unittest.skipUnless(API_READY, "Day 4 solver API is not implemented")


def shortest_repeated_prefix(completed_barcode: str) -> int:
    """Find a period by directly simulating every possible instruction length."""
    for instruction_length in range(1, len(completed_barcode) + 1):
        instructions = completed_barcode[:instruction_length]
        printed = "".join(
            instructions[index % instruction_length]
            for index in range(len(completed_barcode))
        )
        if printed == completed_barcode:
            return instruction_length
    raise AssertionError("every nonempty barcode has a full-length instruction sequence")


def completion_oracle(barcode: str) -> int:
    """Try every concrete r/o completion, then simulate repeated prefixes."""
    wildcard_positions = [
        index for index, character in enumerate(barcode) if character == "?"
    ]
    best = len(barcode)
    for replacements in itertools.product("ro", repeat=len(wildcard_positions)):
        completed = list(barcode)
        for index, replacement in zip(wildcard_positions, replacements):
            completed[index] = replacement
        best = min(best, shortest_repeated_prefix("".join(completed)))
    return best


class ApiContractTests(unittest.TestCase):
    def test_required_api_is_available(self):
        self.assertTrue(MODULE_PATH.is_file(), f"missing solver module: {MODULE_PATH}")
        for name in REQUIRED_API:
            with self.subTest(name=name):
                self.assertTrue(callable(getattr(day4, name, None)), f"missing API: {name}")


@requires_api
class MinimumInstructionsTests(unittest.TestCase):
    def test_public_examples(self):
        examples = {
            "rgbrgbrgbr": 3,
            "?rv": 2,
            "o??v???y": 5,
            "??bg?v??": 4,
            "??b?????": 1,
            "???": 1,
        }
        for barcode, expected in examples.items():
            with self.subTest(barcode=barcode):
                self.assertEqual(day4.minimum_instructions(barcode), expected)

    def test_wildcards_do_not_transitively_hide_conflicting_colors(self):
        self.assertEqual(day4.minimum_instructions("r?o"), 3)

    def test_instruction_length_need_not_divide_barcode_length(self):
        self.assertEqual(day4.minimum_instructions("rgbrg"), 3)

    def test_single_color_and_single_wildcard_need_one_instruction(self):
        for barcode in ("r", "o", "y", "g", "b", "v", "?"):
            with self.subTest(barcode=barcode):
                self.assertEqual(day4.minimum_instructions(barcode), 1)

    def test_matches_completion_oracle_for_all_short_r_o_wildcard_barcodes(self):
        for length in range(1, 7):
            for characters in itertools.product("ro?", repeat=length):
                barcode = "".join(characters)
                with self.subTest(barcode=barcode):
                    self.assertEqual(
                        day4.minimum_instructions(barcode),
                        completion_oracle(barcode),
                    )

    def test_rejects_empty_or_invalid_barcodes(self):
        invalid_barcodes = ("", "R", "x", "roygbV", "r o", "r\to", "r\no")
        for barcode in invalid_barcodes:
            with self.subTest(barcode=barcode):
                with self.assertRaises(ValueError):
                    day4.minimum_instructions(barcode)


@requires_api
class SolveTests(unittest.TestCase):
    def test_public_examples_sum_to_sixteen(self):
        text = "\n".join(
            ("rgbrgbrgbr", "?rv", "o??v???y", "??bg?v??", "??b?????", "???")
        )
        self.assertEqual(day4.solve(text), 16)

    def test_each_public_example_is_supported_as_a_single_line(self):
        examples = {
            "rgbrgbrgbr": 3,
            "?rv": 2,
            "o??v???y": 5,
            "??bg?v??": 4,
            "??b?????": 1,
            "???": 1,
        }
        for text, expected in examples.items():
            with self.subTest(text=text):
                self.assertEqual(day4.solve(text), expected)

    def test_empty_text_returns_zero(self):
        self.assertEqual(day4.solve(""), 0)

    def test_accepts_one_optional_trailing_newline(self):
        self.assertEqual(day4.solve("rgbrg\n"), 3)

    def test_accepts_crlf_line_endings(self):
        self.assertEqual(day4.solve("rgbrg\r\nr?o\r\n"), 6)

    def test_rejects_blank_lines(self):
        for text in ("r\n\no", "\nr", "r\n\n"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    day4.solve(text)

    def test_rejects_invalid_letters_case_and_whitespace(self):
        invalid_inputs = (
            "R",
            "x",
            "roygbV",
            "r o",
            "r\to",
            " r",
            "r ",
            "r\ro",
        )
        for text in invalid_inputs:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    day4.solve(text)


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
            "s=importlib.util.spec_from_file_location('day4_import_check', p); "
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
            input_path.write_text("r?o\n", encoding="utf-8")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                result = day4.main([str(input_path)])

        self.assertEqual(result, 0)
        self.assertEqual(stdout.getvalue(), "Part 1: 3\n")
        self.assertEqual(stderr.getvalue(), "")

    def test_reads_explicit_input_path_and_prints_part1_answer(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "sample.txt"
            input_path.write_text("rgbrg\nr?o\n", encoding="utf-8")
            result = self.run_cli(MODULE_PATH, str(input_path))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Part 1: 6\n")
        self.assertEqual(result.stderr, "")

    def test_default_input_is_relative_to_script_not_working_directory(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            script_directory = root / "script"
            resource_directory = script_directory / "resources"
            unrelated_directory = root / "elsewhere"
            resource_directory.mkdir(parents=True)
            unrelated_directory.mkdir()
            copied_script = script_directory / "day4.py"
            shutil.copyfile(MODULE_PATH, copied_script)
            (resource_directory / "day4_input.txt").write_text(
                "??b?????\n", encoding="utf-8"
            )
            result = self.run_cli(copied_script, cwd=unrelated_directory)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Part 1: 1\n")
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

    def test_reports_invalid_barcode_as_clean_argparse_error(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "invalid.txt"
            input_path.write_text("R\n", encoding="utf-8")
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


class PartTwoTests(unittest.TestCase):
    def solve_part2(self, text: str) -> int:
        from typing import cast

        solver = getattr(day4, "solve_part2", None)
        if not callable(solver):
            self.fail("missing API: solve_part2")
        return cast(int, solver(text))

    def test_screenshot_public_example_is_one_barcode(self):
        text = "\n".join(
            (
                "rro??",
                "?g",
                "?g???",
                "??r?????",
                "??g?",
                "??",
                "yy?v?o",
                "???v",
                "b?g??",
                "?y??v?or",
                "????r?o",
                "??",
                "?????",
                "?r??v?r",
            )
        )

        self.assertEqual(self.solve_part2(text), 16)

    def test_periods_continue_across_line_boundaries(self):
        examples = {
            "r\no": 2,
            "r\nr": 1,
            "rr\noo": 4,
        }
        for text, expected in examples.items():
            with self.subTest(text=text):
                self.assertEqual(day4.solve(text), 2)
                self.assertEqual(self.solve_part2(text), expected)

    def test_wildcards_continue_across_line_boundaries(self):
        self.assertEqual(self.solve_part2("r\n?\no"), 3)

    def test_matches_completion_oracle_for_all_short_split_barcodes(self):
        for length in range(1, 7):
            for characters in itertools.product("ro?", repeat=length):
                barcode = "".join(characters)
                split_text = "\n".join(characters)
                with self.subTest(barcode=barcode):
                    self.assertEqual(
                        self.solve_part2(split_text),
                        completion_oracle(barcode),
                    )

    def test_ignores_lf_crlf_and_blank_lines(self):
        examples = {
            "\n\nr\n\nr\n\n": 1,
            "\r\n\r\nr\r\n\r\no\r\n\r\n": 2,
        }
        for text, expected in examples.items():
            with self.subTest(text=text):
                self.assertEqual(self.solve_part2(text), expected)

    def test_empty_or_newline_only_text_returns_zero(self):
        for text in ("", "\n", "\n\n\n", "\r\n", "\r\n\r\n"):
            with self.subTest(text=text):
                self.assertEqual(self.solve_part2(text), 0)

    def test_rejects_other_whitespace_invalid_characters_and_bare_cr(self):
        invalid_inputs = (
            "R",
            "x",
            "roygbV",
            "r o",
            "r\to",
            " r",
            "r ",
            "r\ro",
            "\r",
        )
        for text in invalid_inputs:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    self.solve_part2(text)


class PartTwoCliTests(unittest.TestCase):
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

    def test_reads_explicit_input_path_and_prints_part2_answer(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "sample.txt"
            input_path.write_text("r\nr\n", encoding="utf-8")
            result = self.run_cli(MODULE_PATH, "--part", "2", str(input_path))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Part 2: 1\n")
        self.assertEqual(result.stderr, "")

    def test_part2_uses_default_input_relative_to_script(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            script_directory = root / "script"
            resource_directory = script_directory / "resources"
            unrelated_directory = root / "elsewhere"
            resource_directory.mkdir(parents=True)
            unrelated_directory.mkdir()
            copied_script = script_directory / "day4.py"
            shutil.copyfile(MODULE_PATH, copied_script)
            (resource_directory / "day4_input.txt").write_text(
                "r\nr\n", encoding="utf-8"
            )
            result = self.run_cli(
                copied_script, "--part", "2", cwd=unrelated_directory
            )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Part 2: 1\n")
        self.assertEqual(result.stderr, "")

    def test_rejects_invalid_part_with_argparse(self):
        result = self.run_cli(MODULE_PATH, "--part", "3")

        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("error:", result.stderr.lower())
        self.assertIn("invalid choice", result.stderr.lower())
        self.assertNotIn("Traceback", result.stderr)

    def test_part1_remains_the_default_and_can_be_selected_explicitly(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "sample.txt"
            input_path.write_text("r\nr\n", encoding="utf-8")
            default_result = self.run_cli(MODULE_PATH, str(input_path))
            explicit_result = self.run_cli(
                MODULE_PATH, "--part", "1", str(input_path)
            )

        for result in (default_result, explicit_result):
            with self.subTest(arguments=result.args):
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, "Part 1: 2\n")
                self.assertEqual(result.stderr, "")


if __name__ == "__main__":
    unittest.main()
