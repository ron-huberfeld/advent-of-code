import contextlib
import importlib.util
import io
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from unittest import mock


YEAR_DIR = Path(__file__).resolve().parents[1]
DAY7_PATH = YEAR_DIR / "day7.py"

OFFICIAL_EXAMPLE = """\
A is at 10606,13707
B is +17,-161 from A
C is -91,+60 from D
E is at 10379,13888
G is +0,-0 from H
SHOVEL is between F and C
F is at 9960,13817
D is between E and B
"""


def load_day7():
    module_name = "aoc_2026_day7_under_test"
    spec = importlib.util.spec_from_file_location(module_name, DAY7_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {DAY7_PATH}")
    module = importlib.util.module_from_spec(spec)
    with mock.patch.dict(sys.modules, {module_name: module}):
        spec.loader.exec_module(module)
    return module


def location_name(index):
    """Return a deterministic uppercase-only location name."""
    letters = []
    index += 1
    while index:
        index, remainder = divmod(index - 1, 26)
        letters.append(chr(ord("A") + remainder))
    return "NODE" + "".join(reversed(letters))


def generated_dag_case(seed=7_026, size=240):
    rng = random.Random(seed)
    names = [location_name(index) for index in range(size)]
    coordinates = {names[0]: (Fraction(-91), Fraction(73))}
    lines = [f"{names[0]} is at -91,+73"]

    for index in range(1, size):
        name = names[index]
        if index > 2 and index % 4 == 0:
            left_index = rng.randrange(index)
            right_index = rng.randrange(index)
            left = names[left_index]
            right = names[right_index]
            left_coordinate = coordinates[left]
            right_coordinate = coordinates[right]
            coordinates[name] = (
                (left_coordinate[0] + right_coordinate[0]) / 2,
                (left_coordinate[1] + right_coordinate[1]) / 2,
            )
            lines.append(f"{name} is between {left} and {right}")
        else:
            parent = names[rng.randrange(index)]
            dx = rng.randint(-1_000, 1_000)
            dy = rng.randint(-1_000, 1_000)
            parent_coordinate = coordinates[parent]
            coordinates[name] = (
                parent_coordinate[0] + dx,
                parent_coordinate[1] + dy,
            )
            lines.append(f"{name} is {dx:+d},{dy:+d} from {parent}")

    target = names[-1]
    lines.append(f"SHOVEL is +0,-0 from {target}")
    rng.shuffle(lines)
    return "\n".join(lines) + "\n", coordinates[target]


class MissingSolverRedGate(unittest.TestCase):
    def test_solver_module_exists(self):
        self.assertTrue(DAY7_PATH.is_file(), "RED: implement 2026/day7.py")


@unittest.skipUnless(DAY7_PATH.is_file(), "dependent on the missing Day 7 solver")
class Day7ContractTests(unittest.TestCase):
    def test_import_is_safe_silent_and_exposes_contract(self):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            module = load_day7()
        self.assertTrue(callable(module.solve))
        self.assertTrue(callable(module.main))
        self.assertEqual("", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())

    def test_official_example(self):
        self.assertEqual((10185, 13797), load_day7().solve(OFFICIAL_EXAMPLE))

    def test_absolute_offset_and_midpoint_declarations(self):
        text = """\
ORIGIN is at +0,-0
EAST is +8,-6 from ORIGIN
SHOVEL is between ORIGIN and EAST
"""
        self.assertEqual((4, -3), load_day7().solve(text))

    def test_dependencies_may_be_shuffled(self):
        text = """\
SHOVEL is -3,+7 from HALF
RIGHT is +10,+2 from LEFT
HALF is between LEFT and RIGHT
LEFT is at -20,40
"""
        self.assertEqual((-18, 48), load_day7().solve(text))

    def test_unrelated_cycles_and_missing_references_do_not_block_target(self):
        text = """\
LOOPA is +1,+1 from LOOPB
BROKEN is between ABSENT and NOWHERE
SHOVEL is +9,-4 from HOME
LOOPB is -1,-1 from LOOPA
HOME is at 12,30
"""
        self.assertEqual((21, 26), load_day7().solve(text))

    def test_repeated_name_definitions_are_retained_as_alternatives(self):
        text = """\
SHOVEL is +2,+4 from ROUTE
SHOVEL is between MISSING and OTHER
ROUTE is at 10,-8
ROUTE is +1,+1 from NOWHERE
"""
        self.assertEqual((12, -4), load_day7().solve(text))

    def test_midpoint_with_the_same_parent(self):
        text = "ANCHOR is at -7,19\nSHOVEL is between ANCHOR and ANCHOR\n"
        self.assertEqual((-7, 19), load_day7().solve(text))

    def test_fractional_midpoint_is_exact_when_used_downstream(self):
        text = """\
LEFT is at 0,0
RIGHT is at 1,1
HALF is between LEFT and RIGHT
SHOVEL is +1,-2 from HALF
"""
        result = load_day7().solve(text)
        self.assertEqual((Fraction(3, 2), Fraction(-3, 2)), result)
        self.assertTrue(all(isinstance(value, Fraction) for value in result))

    def test_negative_and_large_coordinates(self):
        text = """\
LOW is at -999999999999999999999999,+888888888888888888888888
HIGH is +1999999999999999999999998,-1777777777777777777777776 from LOW
SHOVEL is between LOW and HIGH
"""
        self.assertEqual((0, 0), load_day7().solve(text))

    def test_deep_dependency_chain_does_not_require_python_recursion(self):
        depth = 1_500
        names = [location_name(index) for index in range(depth)]
        lines = [f"{names[0]} is at 3,-4"]
        for index in range(1, depth):
            lines.append(f"{names[index]} is +1,-2 from {names[index - 1]}")
        lines.append(f"SHOVEL is +0,+0 from {names[-1]}")
        lines.reverse()
        self.assertEqual(
            (3 + depth - 1, -4 - 2 * (depth - 1)),
            load_day7().solve("\n".join(lines)),
        )

    def test_deterministic_generated_dag_matches_independent_oracle(self):
        text, expected = generated_dag_case()
        self.assertEqual(expected, load_day7().solve(text))

    def test_surrounding_whitespace_crlf_and_final_newline_are_accepted(self):
        text = "  BASE is at +5,-9  \r\n\tSHOVEL is -2,+3 from BASE\t\r\n"
        self.assertEqual((3, -6), load_day7().solve(text))

    def test_invalid_syntax_and_names_are_rejected(self):
        malformed = (
            "SHOVEL is at 1",
            "SHOVEL is at 1,2,3",
            "SHOVEL is at 1, 2",
            "SHOVEL is 1,2 from",
            "SHOVEL is +1,+2 from BASE extra\nBASE is at 0,0",
            "SHOVEL is between LEFT RIGHT",
            "SHOVEL is between LEFT and RIGHT and THIRD",
            "shovel is at 1,2",
            "SHOVEL1 is at 1,2",
            "SHOVEL_NAME is at 1,2",
            "SHOVEL = 1,2",
        )
        module = load_day7()
        for text in malformed:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    module.solve(text)

    def test_empty_and_blank_only_input_are_rejected(self):
        module = load_day7()
        for text in ("", "   ", "\t\r\n"):
            with self.subTest(text=repr(text)):
                with self.assertRaises(ValueError):
                    module.solve(text)

    def test_blank_interior_line_is_rejected(self):
        text = "BASE is at 1,2\n   \nSHOVEL is +3,+4 from BASE\n"
        with self.assertRaises(ValueError):
            load_day7().solve(text)

    def test_missing_shovel_is_rejected(self):
        with self.assertRaises(ValueError):
            load_day7().solve("HOME is at 1,2\nOTHER is +3,+4 from HOME\n")

    def test_unresolvable_shovel_is_rejected(self):
        cases = (
            "SHOVEL is +1,+2 from MISSING\n",
            "SHOVEL is between LEFT and RIGHT\nLEFT is +1,+1 from RIGHT\nRIGHT is -1,-1 from LEFT\n",
        )
        module = load_day7()
        for text in cases:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    module.solve(text)

    def test_main_accepts_explicit_input_and_formats_fractions(self):
        text = "LEFT is at 0,0\nRIGHT is at 1,-1\nSHOVEL is between LEFT and RIGHT\n"
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "public-input.txt"
            input_path.write_text(text, encoding="utf-8")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                result = load_day7().main([str(input_path)])
        self.assertEqual(0, result)
        self.assertEqual("Part 1: 1/2,-1/2\n", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())

    def test_cli_explicit_path_works_from_an_unrelated_directory(self):
        text = "BASE is at -2,5\nSHOVEL is +7,-9 from BASE\n"
        with tempfile.TemporaryDirectory() as temporary_directory:
            temporary_path = Path(temporary_directory)
            input_path = temporary_path / "public-input.txt"
            unrelated_directory = temporary_path / "unrelated"
            unrelated_directory.mkdir()
            input_path.write_text(text, encoding="utf-8")
            completed = subprocess.run(
                [sys.executable, str(DAY7_PATH), str(input_path)],
                cwd=unrelated_directory,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(0, completed.returncode, completed.stderr)
        self.assertEqual("Part 1: 5,-4\n", completed.stdout)
        self.assertEqual("", completed.stderr)

    def test_cli_default_path_is_relative_to_the_script(self):
        text = "BASE is at 4,6\nSHOVEL is -3,+8 from BASE\n"
        with tempfile.TemporaryDirectory() as temporary_directory:
            temporary_path = Path(temporary_directory)
            script_directory = temporary_path / "copied-solver"
            resources_directory = script_directory / "resources"
            unrelated_directory = temporary_path / "unrelated"
            resources_directory.mkdir(parents=True)
            unrelated_directory.mkdir()
            copied_script = script_directory / "day7.py"
            shutil.copy2(DAY7_PATH, copied_script)
            (resources_directory / "day7_input.txt").write_text(text, encoding="utf-8")
            completed = subprocess.run(
                [sys.executable, str(copied_script)],
                cwd=unrelated_directory,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(0, completed.returncode, completed.stderr)
        self.assertEqual("Part 1: 1,14\n", completed.stdout)
        self.assertEqual("", completed.stderr)

    def test_cli_missing_input_has_friendly_nonzero_error(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            missing_path = Path(temporary_directory) / "missing.txt"
            completed = subprocess.run(
                [sys.executable, str(DAY7_PATH), str(missing_path)],
                cwd=temporary_directory,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertNotEqual(0, completed.returncode)
        self.assertTrue(completed.stderr.strip())
        self.assertNotIn("Traceback", completed.stderr)
        self.assertEqual("", completed.stdout)

    def test_cli_invalid_input_has_friendly_nonzero_error(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "invalid.txt"
            input_path.write_text("SHOVEL is nowhere\n", encoding="utf-8")
            completed = subprocess.run(
                [sys.executable, str(DAY7_PATH), str(input_path)],
                cwd=temporary_directory,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertNotEqual(0, completed.returncode)
        self.assertTrue(completed.stderr.strip())
        self.assertNotIn("Traceback", completed.stderr)
        self.assertEqual("", completed.stdout)


if __name__ == "__main__":
    unittest.main()
