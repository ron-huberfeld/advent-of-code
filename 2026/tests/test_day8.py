import contextlib
import importlib.util
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


YEAR_DIR = Path(__file__).resolve().parents[1]
DAY8_PATH = YEAR_DIR / "day8.py"

OFFICIAL_EXAMPLE = """\
Seed: abcde
Password start: 60
Password length: 8
"""


def load_day8():
    module_name = "aoc_2026_day8_under_test"
    spec = importlib.util.spec_from_file_location(module_name, DAY8_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {DAY8_PATH}")
    module = importlib.util.module_from_spec(spec)
    with mock.patch.dict(sys.modules, {module_name: module}):
        spec.loader.exec_module(module)
    return module


def puzzle_input(seed, start, length):
    return (
        f"Seed: {seed}\n"
        f"Password start: {start}\n"
        f"Password length: {length}\n"
    )


def simulate_password(seed, start, length):
    """Direct character-loop oracle, independent of slice-based solutions."""
    characters = list(seed)
    required_length = start - 1 + length
    step = 1
    while len(characters) < required_length:
        source = []
        source_start = step - 1
        for offset in range(step):
            index = source_start + offset
            if index >= len(characters):
                raise ValueError("source extends beyond the string before this step")
            source.append(characters[index])
        for character in reversed(source):
            characters.append(character)
        step += 1

    result = []
    for index in range(start - 1, required_length):
        result.append(characters[index])
    return "".join(result)


class MissingSolverRedGate(unittest.TestCase):
    def test_solver_module_exists(self):
        self.assertTrue(DAY8_PATH.is_file(), "RED: implement 2026/day8.py")


@unittest.skipUnless(DAY8_PATH.is_file(), "dependent on the missing Day 8 solver")
class Day8ContractTests(unittest.TestCase):
    def test_import_is_safe_silent_and_exposes_contract(self):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            module = load_day8()
        self.assertTrue(callable(module.solve))
        self.assertTrue(callable(module.main))
        self.assertEqual("", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())

    def test_official_example(self):
        self.assertEqual("dceacbed", load_day8().solve(OFFICIAL_EXAMPLE))

    def test_official_generated_prefixes(self):
        prefixes = (
            "abcdea",
            "abcdeacb",
            "abcdeacbedc",
            "abcdeacbedccaed",
            "abcdeacbedccaedebcae",
        )
        module = load_day8()
        for prefix in prefixes:
            with self.subTest(prefix=prefix):
                self.assertEqual(
                    prefix,
                    module.solve(puzzle_input("abcde", 1, len(prefix))),
                )

    def test_reverses_each_source_instead_of_appending_it_forward(self):
        self.assertEqual("cb", load_day8().solve(puzzle_input("abcde", 7, 2)))

    def test_repeated_seed_letters_are_preserved(self):
        text = puzzle_input("aabbaa", 9, 17)
        self.assertEqual(simulate_password("aabbaa", 9, 17), load_day8().solve(text))

    def test_two_letter_seed_can_grow_for_distant_windows(self):
        module = load_day8()
        for seed in ("ab", "zz", "pq"):
            with self.subTest(seed=seed):
                self.assertEqual(
                    simulate_password(seed, 75, 19),
                    module.solve(puzzle_input(seed, 75, 19)),
                )

    def test_window_wholly_inside_seed_does_not_extend(self):
        self.assertEqual("bcd", load_day8().solve(puzzle_input("abcde", 2, 3)))

    def test_window_straddles_seed_and_first_append(self):
        self.assertEqual("eac", load_day8().solve(puzzle_input("abcde", 5, 3)))

    def test_zero_length_password_is_empty_without_extension(self):
        module = load_day8()
        self.assertEqual("", module.solve(puzzle_input("abcde", 999, 0)))
        self.assertEqual("", module.solve(puzzle_input("a", 999, 0)))

    def test_singleton_seed_supports_only_available_growth(self):
        module = load_day8()
        self.assertEqual("aa", module.solve(puzzle_input("a", 1, 2)))
        self.assertEqual("a", module.solve(puzzle_input("a", 2, 1)))

    def test_singleton_seed_rejects_an_unavailable_source_slice(self):
        with self.assertRaises(ValueError):
            load_day8().solve(puzzle_input("a", 3, 1))

    def test_many_synthetic_windows_match_direct_character_oracle(self):
        module = load_day8()
        seeds = ("ab", "abc", "wxyz", "aabbaa", "puzzling", "zzzzzz")
        windows = (
            (1, 1),
            (1, 12),
            (2, 7),
            (5, 1),
            (8, 13),
            (31, 9),
            (60, 8),
            (117, 23),
        )
        for seed in seeds:
            for start, length in windows:
                with self.subTest(seed=seed, start=start, length=length):
                    self.assertEqual(
                        simulate_password(seed, start, length),
                        module.solve(puzzle_input(seed, start, length)),
                    )

    def test_fields_are_order_independent(self):
        text = "Password length: 7\nSeed: cabd\nPassword start: 19\n"
        self.assertEqual(
            simulate_password("cabd", 19, 7),
            load_day8().solve(text),
        )

    def test_blank_lines_whitespace_crlf_and_final_newline_are_accepted(self):
        text = (
            "  Password length: 6  \r\n"
            "\r\n"
            "\tSeed: abcde\t\r\n"
            " Password start: 4 \r\n"
        )
        self.assertEqual(
            simulate_password("abcde", 4, 6),
            load_day8().solve(text),
        )

    def test_missing_fields_are_rejected(self):
        malformed = (
            "",
            "\n\t\n",
            "Seed: abcde\nPassword start: 1\n",
            "Seed: abcde\nPassword length: 8\n",
            "Password start: 1\nPassword length: 8\n",
        )
        module = load_day8()
        for text in malformed:
            with self.subTest(text=repr(text)):
                with self.assertRaises(ValueError):
                    module.solve(text)

    def test_duplicate_and_unknown_fields_are_rejected(self):
        malformed = (
            OFFICIAL_EXAMPLE + "Seed: other\n",
            OFFICIAL_EXAMPLE + "Password start: 2\n",
            OFFICIAL_EXAMPLE + "Password length: 3\n",
            OFFICIAL_EXAMPLE + "Part 2: surprise\n",
            OFFICIAL_EXAMPLE + "Unknown: value\n",
        )
        module = load_day8()
        for text in malformed:
            with self.subTest(text=repr(text)):
                with self.assertRaises(ValueError):
                    module.solve(text)

    def test_malformed_lines_and_inexact_labels_are_rejected(self):
        malformed = (
            "Seed abcde\nPassword start: 1\nPassword length: 2\n",
            "Seed:: abcde\nPassword start: 1\nPassword length: 2\n",
            "seed: abcde\nPassword start: 1\nPassword length: 2\n",
            "Seed: abcde\nPassword Start: 1\nPassword length: 2\n",
            "Seed: abcde\nPassword start: 1\nPassword Length: 2\n",
            "Seed: abcde: extra\nPassword start: 1\nPassword length: 2\n",
        )
        module = load_day8()
        for text in malformed:
            with self.subTest(text=repr(text)):
                with self.assertRaises(ValueError):
                    module.solve(text)

    def test_invalid_seeds_are_rejected(self):
        invalid_seeds = ("", "ABC", "abc1", "abc-def", "é", "two words")
        module = load_day8()
        for seed in invalid_seeds:
            with self.subTest(seed=seed):
                with self.assertRaises(ValueError):
                    module.solve(puzzle_input(seed, 1, 1))

    def test_invalid_start_values_are_rejected(self):
        invalid_values = ("0", "-1", "+1", "1.0", " 1 2 ", "one", "")
        module = load_day8()
        for value in invalid_values:
            text = f"Seed: abcde\nPassword start: {value}\nPassword length: 2\n"
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    module.solve(text)

    def test_invalid_length_values_are_rejected(self):
        invalid_values = ("-1", "+1", "1.0", " 1 2 ", "one", "")
        module = load_day8()
        for value in invalid_values:
            text = f"Seed: abcde\nPassword start: 1\nPassword length: {value}\n"
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    module.solve(text)

    def run_cli(self, script, *arguments, cwd=None):
        return subprocess.run(
            [sys.executable, str(script), *map(str, arguments)],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False,
        )

    def assert_friendly_cli_error(self, completed):
        self.assertNotEqual(0, completed.returncode)
        self.assertNotEqual("", completed.stderr.strip())
        self.assertNotIn("Traceback", completed.stderr)
        self.assertEqual("", completed.stdout)

    def test_cli_with_explicit_input_path(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            input_path = root / "example.txt"
            input_path.write_text(OFFICIAL_EXAMPLE, encoding="ascii")
            completed = self.run_cli(DAY8_PATH, input_path, cwd=root)
        self.assertEqual(0, completed.returncode, completed.stderr)
        self.assertEqual("Part 1: dceacbed\n", completed.stdout)
        self.assertEqual("", completed.stderr)

    def test_main_accepts_argv_returns_zero_and_prints_part_one(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "example.txt"
            input_path.write_text(OFFICIAL_EXAMPLE, encoding="ascii")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                result = load_day8().main([str(input_path)])
        self.assertEqual(0, result)
        self.assertEqual("Part 1: dceacbed\n", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())

    def test_cli_default_input_is_relative_to_script_not_working_directory(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            isolated_year = root / "isolated" / "2026"
            resources = isolated_year / "resources"
            unrelated_cwd = root / "unrelated"
            resources.mkdir(parents=True)
            unrelated_cwd.mkdir()
            isolated_script = isolated_year / "day8.py"
            shutil.copyfile(DAY8_PATH, isolated_script)
            (resources / "day8_input.txt").write_text(
                OFFICIAL_EXAMPLE,
                encoding="ascii",
            )
            completed = self.run_cli(isolated_script, cwd=unrelated_cwd)
        self.assertEqual(0, completed.returncode, completed.stderr)
        self.assertEqual("Part 1: dceacbed\n", completed.stdout)
        self.assertEqual("", completed.stderr)

    def test_cli_reports_malformed_input_without_traceback(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            input_path = root / "malformed.txt"
            input_path.write_text("Seed: ABC\n", encoding="ascii")
            completed = self.run_cli(DAY8_PATH, input_path, cwd=root)
        self.assert_friendly_cli_error(completed)

    def test_cli_reports_unreadable_input_without_traceback(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            missing_path = Path(temporary_directory) / "does-not-exist.txt"
            completed = self.run_cli(DAY8_PATH, missing_path)
        self.assert_friendly_cli_error(completed)


if __name__ == "__main__":
    unittest.main()
