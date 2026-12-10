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


# Part 2 tests are intentionally appended so every existing Part 1 byte above is
# retained.  unittest discovery imports this module, so the stale Part 1-stage
# --part guard is replaced below with the completed CLI contract.
import itertools


PART2_DIRECTIONS = {
    "U": (-1, 0),
    "D": (1, 0),
    "L": (0, -1),
    "R": (0, 1),
}


def part2_contract_available():
    if not CONTRACT_AVAILABLE:
        return False
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            module = load_day10()
    except Exception:
        return False
    return all(
        callable(getattr(module, name, None))
        for name in ("minimum_broadcast_instructions", "solve_part2")
    )


def broadcast_transition(walkable, occupied, command):
    """Independent simultaneous transition with fixed-point queue blocking."""
    dr, dc = PART2_DIRECTIONS[command]

    def destination(coordinate):
        row, column = coordinate
        return row + dr, column + dc

    movable = {robot for robot in occupied if destination(robot) in walkable}
    while True:
        blocked = {
            robot
            for robot in movable
            if destination(robot) in occupied and destination(robot) not in movable
        }
        if not blocked:
            break
        movable.difference_update(blocked)

    result = frozenset((occupied - movable) | {destination(robot) for robot in movable})
    if len(result) != len(occupied):
        raise AssertionError("oracle transition allowed robots to overlap")
    return result


def simulate_broadcasts(region_text, commands):
    walkable, occupied, shelters = oracle_region(region_text)
    for command in commands:
        occupied = broadcast_transition(walkable, occupied, command)
    return occupied, shelters


def broadcast_bfs_oracle(region_text):
    """Exact finite-state BFS for tiny public/synthetic Part 2 fixtures."""
    walkable, initial, shelters = oracle_region(region_text)
    if not initial or len(shelters) < len(initial):
        raise ValueError("invalid robot/shelter count")

    queue = deque(((initial, 0),))
    seen = {initial}
    while queue:
        occupied, distance = queue.popleft()
        if occupied <= shelters:
            return distance
        for command in "UDLR":
            next_occupied = broadcast_transition(walkable, occupied, command)
            if next_occupied not in seen:
                seen.add(next_occupied)
                queue.append((next_occupied, distance + 1))
    raise ValueError("broadcast goal unreachable")


PART2_CONTRACT_AVAILABLE = part2_contract_available()


class AAAPart2MissingContractGate(unittest.TestCase):
    def test_part2_contract_exists(self):
        self.assertTrue(
            PART2_CONTRACT_AVAILABLE,
            "RED: add minimum_broadcast_instructions(region_text) and solve_part2(text)",
        )


@unittest.skipUnless(PART2_CONTRACT_AVAILABLE, "dependent on the missing Day 10 Part 2 contract")
class Part2OfficialExampleTests(unittest.TestCase):
    def test_part_two_api_has_exactly_one_argument_per_function(self):
        module = load_day10()
        self.assertEqual(
            1,
            len(inspect.signature(module.minimum_broadcast_instructions).parameters),
        )
        self.assertEqual(1, len(inspect.signature(module.solve_part2).parameters))

    def test_official_sequences_are_independently_simulated(self):
        examples = (
            (OFFICIAL_SAMPLE_1, "RRRRDLLLLDDDDRRUURRDD", 21),
            (OFFICIAL_SAMPLE_2, "DDRRRRDDLLDRDRRR", 16),
            (OFFICIAL_SAMPLE_3, "RRRLDLLDDDDRRDDRRRRUULLLUURRRRDDDD", 34),
        )
        for region, commands, expected in examples:
            with self.subTest(expected=expected):
                occupied, shelters = simulate_broadcasts(region, commands)
                self.assertLessEqual(occupied, shelters)
                self.assertEqual(expected, len(commands))

    def test_official_region_minima(self):
        module = load_day10()
        for region, expected in (
            (OFFICIAL_SAMPLE_1, 21),
            (OFFICIAL_SAMPLE_2, 16),
            (OFFICIAL_SAMPLE_3, 34),
        ):
            with self.subTest(expected=expected):
                self.assertEqual(expected, module.minimum_broadcast_instructions(region))

    def test_official_combined_product(self):
        text = "\n\n".join(
            sample.rstrip("\n")
            for sample in (OFFICIAL_SAMPLE_1, OFFICIAL_SAMPLE_2, OFFICIAL_SAMPLE_3)
        )
        self.assertEqual(11_424, load_day10().solve_part2(text))


@unittest.skipUnless(PART2_CONTRACT_AVAILABLE, "dependent on the missing Day 10 Part 2 contract")
class Part2MovementTests(unittest.TestCase):
    def assert_matches_oracle(self, region):
        expected = broadcast_bfs_oracle(region)
        self.assertEqual(expected, load_day10().minimum_broadcast_instructions(region))

    def test_single_robot_and_extra_shelters(self):
        for region, expected in (("@.S", 2), ("@.SS", 2)):
            with self.subTest(region=region):
                self.assertEqual(expected, broadcast_bfs_oracle(region))
                self.assert_matches_oracle(region)

    def test_disconnected_robots_can_require_different_directions(self):
        region = "######\n#S@###\n######\n###S##\n###@##\n######"
        self.assertEqual(2, broadcast_bfs_oracle(region))
        self.assert_matches_oracle(region)

    def test_sheltered_robot_must_leave_and_return(self):
        region = "@S.S\n@###"
        commands = "RRUR"
        walkable, occupied, shelters = oracle_region(region)
        states = [occupied]
        for command in commands:
            states.append(broadcast_transition(walkable, states[-1], command))
        self.assertIn((0, 1), states[1])
        self.assertNotIn((0, 1), states[2])
        self.assertLessEqual(states[-1], shelters)
        self.assertEqual(4, broadcast_bfs_oracle(region))
        self.assert_matches_oracle(region)

    def test_broadcasts_stall_at_walls_and_bounds(self):
        walkable, occupied, _ = oracle_region("@S")
        for command in "UDL":
            with self.subTest(command=command):
                self.assertEqual(
                    occupied,
                    broadcast_transition(walkable, occupied, command),
                )

    def test_connected_adjacent_robot_train_moves_when_leader_vacates(self):
        walkable, occupied, _ = oracle_region("#@@.SS#")
        self.assertEqual(
            frozenset(((0, 2), (0, 3))),
            broadcast_transition(walkable, occupied, "R"),
        )

    def test_blocked_queue_does_not_overlap(self):
        walkable, occupied, _ = oracle_region("#@@##SS#")
        self.assertEqual(occupied, broadcast_transition(walkable, occupied, "R"))

    def test_thirteen_robots_have_no_arbitrary_small_solver_cutoff(self):
        region = "###############\n#@@@@@@@@@@@@@#\n#SSSSSSSSSSSSS#\n###############"
        self.assertEqual(1, load_day10().minimum_broadcast_instructions(region))

    def test_part1_feasible_region_can_be_broadcast_impossible(self):
        region = "S@.@S"
        self.assertEqual(2, configuration_bfs_oracle(region))
        with self.assertRaises(ValueError):
            broadcast_bfs_oracle(region)
        with self.assertRaises(ValueError):
            load_day10().minimum_broadcast_instructions(region)

    def test_all_valid_one_by_four_layouts_match_bounded_exact_oracle(self):
        module = load_day10()
        for symbols in itertools.product("#.@S", repeat=4):
            region = "".join(symbols)
            robot_count = region.count("@")
            if robot_count == 0 or region.count("S") < robot_count:
                continue
            with self.subTest(region=region):
                try:
                    expected = broadcast_bfs_oracle(region)
                except ValueError:
                    with self.assertRaises(ValueError):
                        module.minimum_broadcast_instructions(region)
                else:
                    self.assertEqual(
                        expected,
                        module.minimum_broadcast_instructions(region),
                    )

    def test_arbitrary_precision_product_is_exact(self):
        region = "@" + "." * 99 + "S"
        text = "\n\n".join(region for _ in range(10))
        self.assertEqual(100**10, load_day10().solve_part2(text))


@unittest.skipUnless(PART2_CONTRACT_AVAILABLE, "dependent on the missing Day 10 Part 2 contract")
class Part2ValidationTests(unittest.TestCase):
    def test_non_text_inputs_are_rejected(self):
        module = load_day10()
        for value in (None, 10, b"@S"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    module.minimum_broadcast_instructions(value)
                with self.assertRaises(ValueError):
                    module.solve_part2(value)

    def test_part2_uses_the_same_input_validation_as_part1(self):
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
            ".S",
            "@.",
            "@@S",
        )
        module = load_day10()
        for text in malformed:
            with self.subTest(text=repr(text)):
                with self.assertRaises(ValueError):
                    module.minimum_broadcast_instructions(text)
                with self.assertRaises(ValueError):
                    module.solve_part2(text)

    def test_crlf_final_newline_and_multiple_regions_are_accepted(self):
        module = load_day10()
        self.assertEqual(2, module.minimum_broadcast_instructions("@.S\r\n"))
        self.assertEqual(4, module.solve_part2("@.S\r\n\r\n@.S\r\n"))

    def test_one_malformed_or_unreachable_region_rejects_whole_input(self):
        module = load_day10()
        for text in ("@S\n\n@ S", "@S\n\nS@.@S"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    module.solve_part2(text)


@unittest.skipUnless(PART2_CONTRACT_AVAILABLE, "dependent on the missing Day 10 Part 2 contract")
class Part2CliTests(unittest.TestCase):
    def run_cli(self, script, *arguments, cwd=None):
        return subprocess.run(
            [sys.executable, str(script), *map(str, arguments)],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_main_part_two_returns_zero_and_prints_answer(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "sample.txt"
            input_path.write_text("@.S\n", encoding="ascii")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                result = load_day10().main(["--part", "2", str(input_path)])
        self.assertEqual(0, result)
        self.assertEqual("Part 2: 2\n", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())

    def test_cli_part_two_explicit_path_works_from_unrelated_cwd(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            input_path = root / "sample.txt"
            unrelated = root / "unrelated"
            unrelated.mkdir()
            input_path.write_text("@.S\n", encoding="ascii")
            completed = self.run_cli(
                DAY10_PATH,
                "--part",
                "2",
                input_path,
                cwd=unrelated,
            )
        self.assertEqual(0, completed.returncode, completed.stderr)
        self.assertEqual("Part 2: 2\n", completed.stdout)
        self.assertEqual("", completed.stderr)

    def test_cli_part_two_default_path_is_relative_to_script(self):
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
            completed = self.run_cli(
                isolated_script,
                "--part",
                "2",
                cwd=unrelated,
            )
        self.assertEqual(0, completed.returncode, completed.stderr)
        self.assertEqual("Part 2: 2\n", completed.stdout)
        self.assertEqual("", completed.stderr)

    def test_cli_rejects_bad_part_with_argparse_error(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "sample.txt"
            input_path.write_text("@S\n", encoding="ascii")
            completed = self.run_cli(DAY10_PATH, "--part", "3", input_path)
        self.assertNotEqual(0, completed.returncode)
        self.assertEqual("", completed.stdout)
        self.assertIn("invalid choice", completed.stderr)
        self.assertNotIn("Traceback", completed.stderr)

    def test_cli_part_two_reports_malformed_and_unreachable_without_tracebacks(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            malformed_path = root / "malformed.txt"
            malformed_path.write_text("@ S\n", encoding="ascii")
            malformed = self.run_cli(DAY10_PATH, "--part", "2", malformed_path)
            unreachable_path = root / "unreachable.txt"
            unreachable_path.write_text("S@.@S\n", encoding="ascii")
            unreachable = self.run_cli(DAY10_PATH, "--part", "2", unreachable_path)
        for completed in (malformed, unreachable):
            self.assertNotEqual(0, completed.returncode)
            self.assertTrue(completed.stderr.strip())
            self.assertNotIn("Traceback", completed.stderr)
            self.assertEqual("", completed.stdout)


def _test_cli_explicit_part_one_preserves_default_behavior(self):
    with tempfile.TemporaryDirectory() as temporary_directory:
        input_path = Path(temporary_directory) / "sample.txt"
        input_path.write_text("@.S\n", encoding="ascii")
        completed = self.run_cli(DAY10_PATH, "--part", "1", input_path)
    self.assertEqual(0, completed.returncode, completed.stderr)
    self.assertEqual("Part 1: 2\n", completed.stdout)
    self.assertEqual("", completed.stderr)


Day10CliTests.test_cli_rejects_part_flag_until_part_two_is_specified = (
    _test_cli_explicit_part_one_preserves_default_behavior
)
