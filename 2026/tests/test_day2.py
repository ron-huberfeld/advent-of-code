import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


MODULE_PATH = Path(__file__).resolve().parents[1] / "day2.py"
SPEC = importlib.util.spec_from_file_location("aoc_2026_day2", MODULE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"could not load {MODULE_PATH}")
day2 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(day2)


class SolveTests(unittest.TestCase):
    def test_official_examples(self):
        examples = {
            "obbvb": 16,
            "roygbv": 11,
            "vbgyor": 30,
            "vvvvvv": 35,
        }
        for program, expected in examples.items():
            with self.subTest(program=program):
                self.assertEqual(day2.solve(program), expected)

    def test_single_red_requires_a_full_cycle(self):
        self.assertEqual(day2.solve("r"), 6)

    def test_single_orange_moves_one_waypoint(self):
        self.assertEqual(day2.solve("o"), 1)

    def test_single_blue_moves_four_waypoints(self):
        self.assertEqual(day2.solve("b"), 4)

    def test_repeated_color_requires_a_full_cycle_each_time(self):
        self.assertEqual(day2.solve("rr"), 12)

    def test_wraps_forward_from_violet_to_red(self):
        self.assertEqual(day2.solve("vr"), 6)

    def test_empty_program_requires_no_movement(self):
        self.assertEqual(day2.solve(""), 0)

    def test_ignores_surrounding_whitespace(self):
        self.assertEqual(day2.solve(" \t\r\nobbvb\n "), 16)

    def test_rejects_interior_whitespace(self):
        for program in ("r o", "r\no", "r\to"):
            with self.subTest(program=program):
                with self.assertRaises(ValueError):
                    day2.solve(program)

    def test_rejects_invalid_characters_and_uppercase(self):
        for program in ("a", "R", "0"):
            with self.subTest(program=program):
                with self.assertRaises(ValueError):
                    day2.solve(program)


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

    def test_reads_input_path_and_prints_part1_answer(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "sample.txt"
            input_path.write_text("obbvb\n", encoding="utf-8")
            result = self.run_cli(MODULE_PATH, str(input_path))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Part 1: 16\n")
        self.assertEqual(result.stderr, "")

    def test_default_input_is_relative_to_script_not_working_directory(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            script_directory = root / "script"
            resource_directory = script_directory / "resources"
            unrelated_directory = root / "elsewhere"
            resource_directory.mkdir(parents=True)
            unrelated_directory.mkdir()
            copied_script = script_directory / "day2.py"
            shutil.copyfile(MODULE_PATH, copied_script)
            (resource_directory / "day2_input.txt").write_text(
                "roygbv\n", encoding="utf-8"
            )
            result = self.run_cli(copied_script, cwd=unrelated_directory)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Part 1: 11\n")
        self.assertEqual(result.stderr, "")

    def test_reports_missing_input_file(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            missing_path = Path(temporary_directory) / "missing.txt"
            result = self.run_cli(MODULE_PATH, str(missing_path))

        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("error:", result.stderr.lower())
        self.assertIn("missing.txt", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_reports_invalid_program(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "invalid.txt"
            input_path.write_text("roYgbv\n", encoding="utf-8")
            result = self.run_cli(MODULE_PATH, str(input_path))

        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("error:", result.stderr.lower())
        self.assertIn("invalid", result.stderr.lower())
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
