import contextlib
import importlib.util
import inspect
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections import deque
from pathlib import Path
from unittest import mock


YEAR_DIR = Path(__file__).resolve().parents[1]
DAY10_PATH = YEAR_DIR / "day10.py"

OFFICIAL_SAMPLE_1 = """\
###################
#@#...#@....#@....#
#.#.#.#.###.#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#....S#...#S#...#S#
###################
"""

OFFICIAL_SAMPLE_2 = """\
#########################
#@..#.#@....#@..#.#@....#
#.###.#.#####.#.#.#####.#
#.....#.#...#.#.#.#.#...#
#####.#.#.###.###.#.#.###
#....S#....S#....S#....S#
#########################
"""

OFFICIAL_SAMPLE_3 = """\
#########################
#@..#...#@....#.#@......#
#.#.#.#.#.#####.#.#.#####
#.#...#.#.#.....#.#.....#
#.#######.#.###.#.#####.#
#...#...#.#...#.#.#...#.#
#.#.#.###.###.#.#.###.#.#
#.#....S#.....#S#...#..S#
#########################
"""


def load_day10():
    module_name = "aoc_2026_day10_under_test"
    spec = importlib.util.spec_from_file_location(module_name, DAY10_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {DAY10_PATH}")
    module = importlib.util.module_from_spec(spec)
    with mock.patch.dict(sys.modules, {module_name: module}):
        spec.loader.exec_module(module)
    return module


def contract_available():
    if not DAY10_PATH.is_file():
        return False
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            module = load_day10()
    except Exception:
        return False
    return all(
        callable(getattr(module, name, None))
        for name in ("minimum_instructions", "solve", "main")
    )


def oracle_region(region_text):
    """Parse one known-valid synthetic region for the independent BFS oracle."""
    normalized = region_text.replace("\r\n", "\n")
    if "\r" in normalized:
        raise ValueError("bare carriage return")
    if normalized.endswith("\n"):
        normalized = normalized[:-1]
    lines = normalized.split("\n")
    if not lines or not lines[0] or any(len(line) != len(lines[0]) for line in lines):
        raise ValueError("oracle region must be nonempty and rectangular")
    if any(symbol not in "#.@S" for line in lines for symbol in line):
        raise ValueError("invalid oracle symbol")

    walkable = set()
    robots = set()
    shelters = set()
    for row, line in enumerate(lines):
        for column, symbol in enumerate(line):
            coordinate = (row, column)
            if symbol != "#":
                walkable.add(coordinate)
            if symbol == "@":
                robots.add(coordinate)
            elif symbol == "S":
                shelters.add(coordinate)
    return frozenset(walkable), frozenset(robots), frozenset(shelters)


def configuration_bfs_oracle(region_text):
    """Minimum moves with indistinguishable robots and real tile occupancy."""
    walkable, initial_robots, shelters = oracle_region(region_text)
    if not initial_robots or len(shelters) < len(initial_robots):
        raise ValueError("invalid robot/shelter count")

    queue = deque(((initial_robots, 0),))
    seen = {initial_robots}
    while queue:
        occupied, distance = queue.popleft()
        if occupied <= shelters:
            return distance
        for row, column in sorted(occupied):
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                destination = (row + dr, column + dc)
                if destination not in walkable or destination in occupied:
                    continue
                next_occupied = frozenset((occupied - {(row, column)}) | {destination})
                if next_occupied not in seen:
                    seen.add(next_occupied)
                    queue.append((next_occupied, distance + 1))
    raise ValueError("unreachable shelters")


CONTRACT_AVAILABLE = contract_available()


class MissingSolverRedGate(unittest.TestCase):
    def test_day10_contract_exists(self):
        self.assertTrue(
            CONTRACT_AVAILABLE,
            "RED: implement 2026/day10.py with minimum_instructions(region_text), solve(text), and main(argv=None)",
        )


@unittest.skipUnless(CONTRACT_AVAILABLE, "dependent on the missing Day 10 contract")
class Day10ContractTests(unittest.TestCase):
    def test_import_is_safe_silent_and_exposes_exact_contract(self):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            module = load_day10()
        self.assertTrue(callable(module.minimum_instructions))
        self.assertTrue(callable(module.solve))
        self.assertTrue(callable(module.main))
        self.assertEqual("", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())

        self.assertEqual(1, len(inspect.signature(module.minimum_instructions).parameters))
        self.assertEqual(1, len(inspect.signature(module.solve).parameters))
        main_parameters = tuple(inspect.signature(module.main).parameters.values())
        self.assertEqual(1, len(main_parameters))
        self.assertIsNone(main_parameters[0].default)

    def test_official_region_minima(self):
        module = load_day10()
        for region, expected in (
            (OFFICIAL_SAMPLE_1, 28),
            (OFFICIAL_SAMPLE_2, 36),
            (OFFICIAL_SAMPLE_3, 48),
        ):
            with self.subTest(expected=expected):
                self.assertEqual(expected, module.minimum_instructions(region))

    def test_official_combined_product(self):
        text = "\n\n".join(
            sample.rstrip("\n")
            for sample in (OFFICIAL_SAMPLE_1, OFFICIAL_SAMPLE_2, OFFICIAL_SAMPLE_3)
        )
        self.assertEqual(48_384, load_day10().solve(text))


@unittest.skipUnless(CONTRACT_AVAILABLE, "dependent on the missing Day 10 contract")
class Day10MovementTests(unittest.TestCase):
    def assert_matches_oracle(self, region):
        expected = configuration_bfs_oracle(region)
        self.assertEqual(expected, load_day10().minimum_instructions(region))

    def test_configuration_oracle_checks_robot_occupancy_and_narrow_corridors(self):
        fixtures = (
            "#@@..SS#",
            "#@.@..SS#",
            "#####\n#@S##\n#@.S#\n#####",
        )
        for region in fixtures:
            with self.subTest(region=region):
                self.assert_matches_oracle(region)

    def test_connected_assignment_where_robot_order_greedy_is_suboptimal(self):
        region = "#S@.@...S#"
        self.assertEqual(5, configuration_bfs_oracle(region))
        self.assert_matches_oracle(region)

    def test_cycles_and_multiple_robots_in_one_component(self):
        region = "#####\n#@..#\n#.#S#\n#@.S#\n#####"
        self.assert_matches_oracle(region)

    def test_extra_shelters_are_legal(self):
        region = "@..S.S"
        self.assertEqual(3, configuration_bfs_oracle(region))
        self.assert_matches_oracle(region)

    def test_disconnected_components_are_legal_when_each_is_feasible(self):
        region = "@S#@.S"
        self.assertEqual(3, configuration_bfs_oracle(region))
        self.assert_matches_oracle(region)

    def test_wall_border_is_not_required(self):
        region = "@.S"
        self.assertEqual(2, configuration_bfs_oracle(region))
        self.assert_matches_oracle(region)

    def test_thirteen_robots_have_no_arbitrary_small_solver_cutoff(self):
        region = "###############\n#@@@@@@@@@@@@@#\n#SSSSSSSSSSSSS#\n###############"
        # Each of the 13 robots needs at least one move, and moving each straight
        # down reaches a distinct shelter in exactly 13 moves.
        self.assertEqual(13, load_day10().minimum_instructions(region))

    def test_synthetic_fixed_fixtures_are_grounded_by_configuration_bfs(self):
        fixtures = (
            "@S",
            "@..S",
            "#S@.@...S#",
            "@S#@.S",
            "#####\n#@..#\n#.#S#\n#@.S#\n#####",
        )
        module = load_day10()
        for region in fixtures:
            with self.subTest(region=region):
                expected = configuration_bfs_oracle(region)
                self.assertEqual(expected, module.minimum_instructions(region))

    def test_arbitrary_precision_product_is_not_truncated(self):
        region = "@" + "." * 99 + "S"
        text = "\n\n".join(region for _ in range(10))
        self.assertEqual(100**10, load_day10().solve(text))


@unittest.skipUnless(CONTRACT_AVAILABLE, "dependent on the missing Day 10 contract")
class Day10InputValidationTests(unittest.TestCase):
    def test_crlf_and_one_final_newline_are_accepted(self):
        module = load_day10()
        region = "@.S\n"
        self.assertEqual(2, module.minimum_instructions(region))
        self.assertEqual(2, module.minimum_instructions(region.replace("\n", "\r\n")))

        combined = "@S\r\n\r\n@.S\r\n"
        self.assertEqual(2, module.solve(combined))

    def test_empty_ragged_whitespace_invalid_symbols_and_bare_cr_are_rejected(self):
        malformed = (
            "",
            "\n",
            "   ",
            "@S\n@",
            "@ S",
            "@\tS",
            "@?S",
            "@s",
            "@éS",
            "@S\r",
        )
        module = load_day10()
        for text in malformed:
            with self.subTest(text=repr(text)):
                with self.assertRaises(ValueError):
                    module.minimum_instructions(text)
                with self.assertRaises(ValueError):
                    module.solve(text)

    def test_regions_require_robots_and_enough_shelters(self):
        invalid = (".S", "@.", "@@S")
        module = load_day10()
        for region in invalid:
            with self.subTest(region=region):
                with self.assertRaises(ValueError):
                    module.minimum_instructions(region)
                with self.assertRaises(ValueError):
                    module.solve(region)

    def test_unreachable_and_disconnected_infeasible_regions_raise_value_error(self):
        invalid = (
            "@#S",
            "@.#SS",
            "#####\n#@#S#\n#####",
        )
        module = load_day10()
        for region in invalid:
            with self.subTest(region=region):
                with self.assertRaises(ValueError):
                    module.minimum_instructions(region)
                with self.assertRaises(ValueError):
                    module.solve(region)

    def test_one_malformed_region_rejects_the_whole_input(self):
        with self.assertRaises(ValueError):
            load_day10().solve("@S\n\n@ S")


@unittest.skipUnless(CONTRACT_AVAILABLE, "dependent on the missing Day 10 contract")
class Day10CliTests(unittest.TestCase):
    def run_cli(self, script, *arguments, cwd=None):
        return subprocess.run(
            [sys.executable, str(script), *map(str, arguments)],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False,
        )

    def assert_friendly_error(self, completed):
        self.assertNotEqual(0, completed.returncode)
        self.assertTrue(completed.stderr.strip())
        self.assertNotIn("Traceback", completed.stderr)
        self.assertEqual("", completed.stdout)

    def test_main_accepts_argv_returns_zero_and_prints_part_one(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "sample.txt"
            input_path.write_text("@.S\n", encoding="ascii")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                result = load_day10().main([str(input_path)])
        self.assertEqual(0, result)
        self.assertEqual("Part 1: 2\n", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())

    def test_cli_explicit_path_works_from_unrelated_cwd(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            input_path = root / "sample.txt"
            unrelated = root / "unrelated"
            unrelated.mkdir()
            input_path.write_text("@.S\n", encoding="ascii")
            completed = self.run_cli(DAY10_PATH, input_path, cwd=unrelated)
        self.assertEqual(0, completed.returncode, completed.stderr)
        self.assertEqual("Part 1: 2\n", completed.stdout)
        self.assertEqual("", completed.stderr)

    def test_cli_default_path_is_relative_to_script(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            isolated_year = root / "isolated" / "2026"
            resources = isolated_year / "resources"
            unrelated = root / "unrelated"
            resources.mkdir(parents=True)
            unrelated.mkdir()
            isolated_script = isolated_year / "day10.py"
            shutil.copyfile(DAY10_PATH, isolated_script)
            (resources / "day10_input.txt").write_text("@.S\n", encoding="ascii")
            completed = self.run_cli(isolated_script, cwd=unrelated)
        self.assertEqual(0, completed.returncode, completed.stderr)
        self.assertEqual("Part 1: 2\n", completed.stdout)
        self.assertEqual("", completed.stderr)

    def test_cli_reports_missing_malformed_and_unreachable_without_tracebacks(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            missing = self.run_cli(DAY10_PATH, root / "missing.txt", cwd=root)

            malformed_path = root / "malformed.txt"
            malformed_path.write_text("@ S\n", encoding="ascii")
            malformed = self.run_cli(DAY10_PATH, malformed_path, cwd=root)

            unreachable_path = root / "unreachable.txt"
            unreachable_path.write_text("@#S\n", encoding="ascii")
            unreachable = self.run_cli(DAY10_PATH, unreachable_path, cwd=root)

        for completed in (missing, malformed, unreachable):
            self.assert_friendly_error(completed)

    def test_cli_rejects_part_flag_until_part_two_is_specified(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "sample.txt"
            input_path.write_text("@S\n", encoding="ascii")
            completed = self.run_cli(DAY10_PATH, "--part", "1", input_path)
        self.assert_friendly_error(completed)


if __name__ == "__main__":
    unittest.main()
