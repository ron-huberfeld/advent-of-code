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

PART2_START_OFFSET = 100_000_000_000_000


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


def generated_length(seed_length, completed_steps):
    return seed_length + completed_steps * (completed_steps + 1) // 2


def ancestry_character(seed, position):
    """Resolve one generated character using exact one-based ancestry."""
    seed_length = len(seed)
    while position > seed_length:
        low = 1
        high = 1
        while generated_length(seed_length, high) < position:
            high *= 2
        while low < high:
            middle = (low + high) // 2
            if generated_length(seed_length, middle) < position:
                low = middle + 1
            else:
                high = middle

        step = low
        previous_length = generated_length(seed_length, step - 1)
        appended_offset = position - previous_length
        position = 2 * step - appended_offset

    return seed[position - 1]


def part2_password_oracle(seed, original_start, length):
    adjusted_start = original_start + PART2_START_OFFSET
    return "".join(
        ancestry_character(seed, position)
        for position in range(adjusted_start, adjusted_start + length)
    )


def first_step_ending_at_or_after(seed_length, position):
    low = 1
    high = 1
    while generated_length(seed_length, high) < position:
        high *= 2
    while low < high:
        middle = (low + high) // 2
        if generated_length(seed_length, middle) < position:
            low = middle + 1
        else:
            high = middle
    return low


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


def part2_solver_is_available():
    if not DAY8_PATH.is_file():
        return False
    return callable(getattr(load_day8(), "solve_part2", None))


PART2_SOLVER_AVAILABLE = part2_solver_is_available()


class MissingPart2SolverRedGate(unittest.TestCase):
    def test_solve_part2_api_exists(self):
        self.assertTrue(
            PART2_SOLVER_AVAILABLE,
            "RED: implement solve_part2(text) for Day 8 Part 2",
        )


@unittest.skipUnless(PART2_SOLVER_AVAILABLE, "dependent on the missing Part 2 solver")
class Day8Part2ContractTests(unittest.TestCase):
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

    def test_official_part2_example(self):
        self.assertEqual("edebcaac", load_day8().solve_part2(OFFICIAL_EXAMPLE))

    def test_synthetic_windows_match_exact_ancestry_oracle(self):
        module = load_day8()
        cases = (
            ("abcde", 1, 13),
            ("cabdef", 37, 19),
            ("puzzling", 81_337, 31),
            ("aabbaa", 999_999, 23),
        )
        for seed, start, length in cases:
            with self.subTest(seed=seed, start=start, length=length):
                self.assertEqual(
                    part2_password_oracle(seed, start, length),
                    module.solve_part2(puzzle_input(seed, start, length)),
                )

    def test_windows_cross_triangular_append_boundaries(self):
        module = load_day8()
        for seed in ("abcdefg", "qwerty"):
            step = first_step_ending_at_or_after(
                len(seed),
                PART2_START_OFFSET + 20,
            )
            boundary = generated_length(len(seed), step)
            for adjusted_start in (boundary - 1, boundary, boundary + 1):
                original_start = adjusted_start - PART2_START_OFFSET
                self.assertGreater(original_start, 0)
                with self.subTest(seed=seed, adjusted_start=adjusted_start):
                    self.assertEqual(
                        part2_password_oracle(seed, original_start, 5),
                        module.solve_part2(
                            puzzle_input(seed, original_start, 5)
                        ),
                    )

    def test_nonpalindromic_seed_preserves_reversal_and_one_based_indexing(self):
        module = load_day8()
        seed = "abcdefghijk"
        for start in (2, 17, 61, 10_003):
            with self.subTest(start=start):
                self.assertEqual(
                    part2_password_oracle(seed, start, 17),
                    module.solve_part2(puzzle_input(seed, start, 17)),
                )

    def test_start_beyond_binary64_exact_integer_range(self):
        seed = "nonpalindrome"
        start = 2**53 + 12_345
        length = 29
        self.assertEqual(
            part2_password_oracle(seed, start, length),
            load_day8().solve_part2(puzzle_input(seed, start, length)),
        )

    def test_zero_length_is_empty_without_requiring_growth(self):
        module = load_day8()
        self.assertEqual("", module.solve_part2(puzzle_input("abcde", 1, 0)))
        self.assertEqual("", module.solve_part2(puzzle_input("a", 999, 0)))

    def test_singleton_positive_length_rejects_unavailable_source(self):
        with self.assertRaises(ValueError):
            load_day8().solve_part2(puzzle_input("a", 1, 1))

    def test_malformed_data_is_rejected_consistently_with_part1(self):
        malformed = (
            "",
            "Seed: abcde\nPassword start: 1\n",
            OFFICIAL_EXAMPLE + "Seed: duplicate\n",
            "Seed: ABC\nPassword start: 1\nPassword length: 2\n",
            "Seed: abcde\nPassword start: 0\nPassword length: 2\n",
            "Seed: abcde\nPassword start: 1\nPassword length: -1\n",
            OFFICIAL_EXAMPLE + "Unknown: value\n",
        )
        module = load_day8()
        for text in malformed:
            with self.subTest(text=repr(text)):
                with self.assertRaises(ValueError):
                    module.solve(text)
                with self.assertRaises(ValueError):
                    module.solve_part2(text)

    def test_cli_part2_with_explicit_input_from_unrelated_cwd(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            input_path = root / "example.txt"
            unrelated_cwd = root / "unrelated"
            unrelated_cwd.mkdir()
            input_path.write_text(OFFICIAL_EXAMPLE, encoding="ascii")
            completed = self.run_cli(
                DAY8_PATH,
                "--part",
                "2",
                input_path,
                cwd=unrelated_cwd,
            )
        self.assertEqual(0, completed.returncode, completed.stderr)
        self.assertEqual("Part 2: edebcaac\n", completed.stdout)
        self.assertEqual("", completed.stderr)

    def test_cli_part2_default_input_is_relative_to_script(self):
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
            completed = self.run_cli(
                isolated_script,
                "--part",
                "2",
                cwd=unrelated_cwd,
            )
        self.assertEqual(0, completed.returncode, completed.stderr)
        self.assertEqual("Part 2: edebcaac\n", completed.stdout)
        self.assertEqual("", completed.stderr)

    def test_cli_omitted_and_explicit_part1_are_compatible(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            input_path = root / "example.txt"
            input_path.write_text(OFFICIAL_EXAMPLE, encoding="ascii")
            omitted = self.run_cli(DAY8_PATH, input_path, cwd=root)
            explicit = self.run_cli(
                DAY8_PATH,
                "--part",
                "1",
                input_path,
                cwd=root,
            )
        self.assertEqual(0, omitted.returncode, omitted.stderr)
        self.assertEqual("Part 1: dceacbed\n", omitted.stdout)
        self.assertEqual("", omitted.stderr)
        self.assertEqual(0, explicit.returncode, explicit.stderr)
        self.assertEqual(omitted.stdout, explicit.stdout)
        self.assertEqual("", explicit.stderr)

    def test_cli_rejects_invalid_part_without_traceback(self):
        completed = self.run_cli(DAY8_PATH, "--part", "3")
        self.assert_friendly_cli_error(completed)

    def test_cli_part2_reports_malformed_input_without_traceback(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "malformed.txt"
            input_path.write_text("Seed: ABC\n", encoding="ascii")
            completed = self.run_cli(DAY8_PATH, "--part", "2", input_path)
        self.assert_friendly_cli_error(completed)


if __name__ == "__main__":
    unittest.main()
