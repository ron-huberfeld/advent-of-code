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
DAY9_PATH = YEAR_DIR / "day9.py"

OFFICIAL_SAMPLE_1 = """\
...#..
......
F...F.
L..7..
......
...#..
"""
OFFICIAL_SAMPLE_1_REPAIRED = """\
F-7#F7
L.....
F..JF.
L..7..
F.....
L-J#LJ"""

OFFICIAL_SAMPLE_2 = "F-7\n|#|\nL-J\n"

OFFICIAL_SAMPLE_3 = """\
..........
.|.F..|...
..|....-..
...L.F-..J
L...#...-.
.....-...|
..7#L..|..
|.........
..||..-.-.
..........
"""
OFFICIAL_SAMPLE_3_REPAIRED = """\
F7F-.....7
|||F..|L..
..||FJL-..
...LJF-..J
L..7#L..-7
F..JF-.F7|
|F7#L..|||
|||F...JLJ
||||..---7
LJLJL----J"""

SHAPE_EDGES = {
    "|": frozenset(("U", "D")),
    "-": frozenset(("L", "R")),
    "F": frozenset(("D", "R")),
    "7": frozenset(("D", "L")),
    "L": frozenset(("U", "R")),
    "J": frozenset(("U", "L")),
}
SHAPE_COSTS = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}
STEPS = {
    "U": (-1, 0, "D"),
    "D": (1, 0, "U"),
    "L": (0, -1, "R"),
    "R": (0, 1, "L"),
}


def load_day9():
    module_name = "aoc_2026_day9_under_test"
    spec = importlib.util.spec_from_file_location(module_name, DAY9_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {DAY9_PATH}")
    module = importlib.util.module_from_spec(spec)
    with mock.patch.dict(sys.modules, {module_name: module}):
        spec.loader.exec_module(module)
    return module


def contract_available():
    if not DAY9_PATH.is_file():
        return False
    try:
        module = load_day9()
    except Exception:
        return False
    return all(callable(getattr(module, name, None)) for name in ("repair", "solve", "main"))


def parse_oracle_grid(text):
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    lines = [line[:-1] if line.endswith("\r") else line for line in lines]
    if not lines or not lines[0] or any(len(line) != len(lines[0]) for line in lines):
        raise ValueError("grid must be nonempty and rectangular")
    if any(character not in "#.|-F7LJ" for line in lines for character in line):
        raise ValueError("invalid grid symbol")
    return lines


def edge_degree_oracle(text):
    """Arc-consistency oracle expressed only in reciprocal edge degrees."""
    lines = parse_oracle_grid(text)
    height = len(lines)
    width = len(lines[0])
    all_shapes = frozenset(SHAPE_EDGES)
    domains = []
    for line in lines:
        row = []
        for character in line:
            if character == "#":
                row.append(None)
            elif character == ".":
                row.append(all_shapes)
            else:
                row.append(frozenset((character,)))
        domains.append(row)

    rounds = 0
    while True:
        revised = [[domain for domain in row] for row in domains]
        changed = False
        for row in range(height):
            for column in range(width):
                domain = domains[row][column]
                if domain is None:
                    continue
                kept = set()
                for shape in domain:
                    edges = SHAPE_EDGES[shape]
                    supported = True
                    for direction, (dr, dc, opposite) in STEPS.items():
                        other_row = row + dr
                        other_column = column + dc
                        if not (0 <= other_row < height and 0 <= other_column < width):
                            if direction in edges:
                                supported = False
                                break
                            continue
                        neighbor = domains[other_row][other_column]
                        if neighbor is None:
                            if direction in edges:
                                supported = False
                                break
                            continue
                        wants_edge = direction in edges
                        if not any(
                            (opposite in SHAPE_EDGES[other]) == wants_edge
                            for other in neighbor
                        ):
                            supported = False
                            break
                    if supported:
                        kept.add(shape)
                if not kept:
                    raise ValueError("inconsistent board")
                frozen = frozenset(kept)
                revised[row][column] = frozen
                changed |= frozen != domain
        if not changed:
            break
        domains = revised
        rounds += 1

    repaired_rows = []
    total = 0
    for row, line in enumerate(lines):
        repaired = []
        for column, character in enumerate(line):
            domain = domains[row][column]
            if domain is None:
                repaired.append("#")
            elif len(domain) == 1:
                shape = next(iter(domain))
                repaired.append(shape)
                total += SHAPE_COSTS[shape] * (1 + row + 1000 * column)
            else:
                repaired.append(".")
        repaired_rows.append("".join(repaired))
    return "\n".join(repaired_rows), total, rounds


def damage(board, coordinates):
    rows = [list(row) for row in board.splitlines()]
    for row, column in coordinates:
        if rows[row][column] == "#":
            raise AssertionError("synthetic damage cannot replace an obstruction")
        rows[row][column] = "."
    return "\n".join("".join(row) for row in rows)


CONTRACT_AVAILABLE = contract_available()


class MissingSolverRedGate(unittest.TestCase):
    def test_day9_contract_exists(self):
        self.assertTrue(
            CONTRACT_AVAILABLE,
            "RED: implement 2026/day9.py with repair(text), solve(text), and main(argv=None)",
        )


@unittest.skipUnless(CONTRACT_AVAILABLE, "dependent on the missing Day 9 contract")
class Day9ContractTests(unittest.TestCase):
    def test_import_is_safe_silent_and_exposes_contract(self):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            module = load_day9()
        self.assertTrue(callable(module.repair))
        self.assertTrue(callable(module.solve))
        self.assertTrue(callable(module.main))
        self.assertEqual("", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())

    def test_official_sample_1_repairs_and_sums(self):
        module = load_day9()
        self.assertEqual(OFFICIAL_SAMPLE_1_REPAIRED, module.repair(OFFICIAL_SAMPLE_1))
        self.assertEqual(290_521, module.solve(OFFICIAL_SAMPLE_1))

    def test_official_sample_2_undamaged_grid_counts_existing_traces(self):
        module = load_day9()
        self.assertEqual("F-7\n|#|\nL-J", module.repair(OFFICIAL_SAMPLE_2))
        self.assertEqual(50_104, module.solve(OFFICIAL_SAMPLE_2))

    def test_official_sample_3_repairs_and_sums(self):
        module = load_day9()
        self.assertEqual(OFFICIAL_SAMPLE_3_REPAIRED, module.repair(OFFICIAL_SAMPLE_3))
        self.assertEqual(1_853_455, module.solve(OFFICIAL_SAMPLE_3))

    def test_independent_oracle_agrees_with_all_official_repairs(self):
        cases = (
            (OFFICIAL_SAMPLE_1, OFFICIAL_SAMPLE_1_REPAIRED, 290_521),
            (OFFICIAL_SAMPLE_2, "F-7\n|#|\nL-J", 50_104),
            (OFFICIAL_SAMPLE_3, OFFICIAL_SAMPLE_3_REPAIRED, 1_853_455),
        )
        for text, expected_repair, expected_total in cases:
            with self.subTest(expected_total=expected_total):
                repair, total, _ = edge_degree_oracle(text)
                self.assertEqual(expected_repair, repair)
                self.assertEqual(expected_total, total)

    def test_border_and_obstruction_constraints_force_shapes(self):
        text = ".-.\n.#.\n.-."
        expected = "F-7\n|#|\nL-J"
        module = load_day9()
        self.assertEqual(expected, module.repair(text))
        self.assertEqual(50_104, module.solve(text))

    def test_ambiguous_tiles_remain_damaged_without_speculation(self):
        text = "....\n....\n....\n...."
        expected, expected_total, _ = edge_degree_oracle(text)
        self.assertIn(".", expected)
        module = load_day9()
        self.assertEqual(expected, module.repair(text))
        self.assertEqual(expected_total, module.solve(text))

    def test_repair_is_idempotent_at_the_fixed_point(self):
        module = load_day9()
        for text in (OFFICIAL_SAMPLE_1, OFFICIAL_SAMPLE_3, "....\n....\n....\n...."):
            with self.subTest(text=text):
                repaired = module.repair(text)
                self.assertEqual(repaired, module.repair(repaired))

    def test_propagation_continues_for_multiple_waves(self):
        _, _, rounds = edge_degree_oracle(OFFICIAL_SAMPLE_1)
        self.assertGreaterEqual(rounds, 2, "sample must exercise repeated narrowing")
        self.assertEqual(OFFICIAL_SAMPLE_1_REPAIRED, load_day9().repair(OFFICIAL_SAMPLE_1))

    def test_generated_valid_boards_match_independent_edge_oracle(self):
        boards = (
            ("F--7\n|##|\nL--J", ((0, 0), (0, 2), (1, 0), (2, 1), (2, 3))),
            ("F7#F7\nLJ#LJ", ((0, 0), (1, 1), (0, 3), (1, 4))),
            ("F--7\n|F7|\n|LJ|\nL--J", tuple((r, c) for r in range(4) for c in range(4))),
        )
        module = load_day9()
        for board, damaged_coordinates in boards:
            text = damage(board, damaged_coordinates)
            expected_repair, expected_total, _ = edge_degree_oracle(text)
            with self.subTest(board=board):
                self.assertEqual(expected_repair, module.repair(text))
                self.assertEqual(expected_total, module.solve(text))

    def test_disconnected_loops_are_legal(self):
        text = "F7#F7\nLJ#LJ"
        module = load_day9()
        self.assertEqual(text, module.repair(text))
        self.assertEqual(148_120, module.solve(text))

    def test_row_and_column_factors_are_not_transposed(self):
        horizontal = "F7#F7\nLJ#LJ"
        vertical = "F7\nLJ\n##\nF7\nLJ"
        module = load_day9()
        self.assertEqual(148_120, module.solve(horizontal))
        self.assertEqual(40_228, module.solve(vertical))

    def test_obstruction_only_boards_are_legal_and_cost_zero(self):
        module = load_day9()
        for text, expected in (("#", "#"), ("##\n##\n", "##\n##")):
            with self.subTest(text=text):
                self.assertEqual(expected, module.repair(text))
                self.assertEqual(0, module.solve(text))

    def test_crlf_and_one_final_newline_are_accepted(self):
        module = load_day9()
        crlf = OFFICIAL_SAMPLE_2.replace("\n", "\r\n")
        self.assertEqual("F-7\n|#|\nL-J", module.repair(crlf))
        self.assertEqual(50_104, module.solve(crlf))

    def test_empty_ragged_invalid_symbols_and_whitespace_are_rejected(self):
        malformed = (
            "",
            "\n",
            "F7\nL",
            "F7\nLJ\n\n",
            "F7\nLJ\n ",
            "F 7\nL-J",
            "F\t7\nL-J",
            "F?7\nL-J",
            "f-7\nL-J",
        )
        module = load_day9()
        for text in malformed:
            with self.subTest(text=repr(text)):
                with self.assertRaises(ValueError):
                    module.repair(text)
                with self.assertRaises(ValueError):
                    module.solve(text)

    def test_inconsistent_connections_are_rejected(self):
        inconsistent = (
            "-",
            "F7\nL-",
            "F#7\nL-J",
            ".#.",
        )
        module = load_day9()
        for text in inconsistent:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    module.repair(text)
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

    def assert_friendly_error(self, completed):
        self.assertNotEqual(0, completed.returncode)
        self.assertTrue(completed.stderr.strip())
        self.assertNotIn("Traceback", completed.stderr)
        self.assertEqual("", completed.stdout)

    def test_main_accepts_argv_returns_zero_and_prints_part_one(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "sample.txt"
            input_path.write_text(OFFICIAL_SAMPLE_1, encoding="ascii")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                result = load_day9().main([str(input_path)])
        self.assertEqual(0, result)
        self.assertEqual("Part 1: 290521\n", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())

    def test_cli_explicit_path_works_from_unrelated_cwd(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            input_path = root / "sample.txt"
            unrelated = root / "unrelated"
            unrelated.mkdir()
            input_path.write_text(OFFICIAL_SAMPLE_1, encoding="ascii")
            completed = self.run_cli(DAY9_PATH, input_path, cwd=unrelated)
        self.assertEqual(0, completed.returncode, completed.stderr)
        self.assertEqual("Part 1: 290521\n", completed.stdout)
        self.assertEqual("", completed.stderr)

    def test_cli_default_path_is_relative_to_script(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            isolated_year = root / "isolated" / "2026"
            resources = isolated_year / "resources"
            unrelated = root / "unrelated"
            resources.mkdir(parents=True)
            unrelated.mkdir()
            isolated_script = isolated_year / "day9.py"
            shutil.copyfile(DAY9_PATH, isolated_script)
            (resources / "day9_input.txt").write_text(OFFICIAL_SAMPLE_1, encoding="ascii")
            completed = self.run_cli(isolated_script, cwd=unrelated)
        self.assertEqual(0, completed.returncode, completed.stderr)
        self.assertEqual("Part 1: 290521\n", completed.stdout)
        self.assertEqual("", completed.stderr)

    def test_cli_reports_missing_and_malformed_inputs_without_tracebacks(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            missing = self.run_cli(DAY9_PATH, root / "missing.txt", cwd=root)
            malformed_path = root / "malformed.txt"
            malformed_path.write_text("F?7\nL-J\n", encoding="ascii")
            malformed = self.run_cli(DAY9_PATH, malformed_path, cwd=root)
        self.assert_friendly_error(missing)
        self.assert_friendly_error(malformed)


PART2_SAMPLE_1_REPAIRED = """\
F-7#F7
L7|FJ|
FJLJFJ
L7F7L7
FJ|L7|
L-J#LJ"""

PART2_SAMPLE_3_REPAIRED = """\
F7F-7F7F-7
|||FJ||L7|
||||FJL-J|
|LJLJF---J
L--7#L---7
F--JF-7F7|
|F7#L7||||
|||F7|LJLJ
|||||L---7
LJLJL----J"""

EDGE_TO_SHAPE = {edges: shape for shape, edges in SHAPE_EDGES.items()}


def assert_single_loop(test_case, repaired):
    """Independently verify that all non-obstructions form one closed loop."""
    rows = parse_oracle_grid(repaired)
    height = len(rows)
    width = len(rows[0])
    traces = {
        (row, column)
        for row in range(height)
        for column in range(width)
        if rows[row][column] != "#"
    }
    test_case.assertTrue(traces, "a Part 2 repair must contain a loop")

    graph = {}
    for row, column in traces:
        shape = rows[row][column]
        test_case.assertIn(shape, SHAPE_EDGES)
        neighbors = set()
        for direction in SHAPE_EDGES[shape]:
            dr, dc, opposite = STEPS[direction]
            neighbor = (row + dr, column + dc)
            test_case.assertIn(neighbor, traces, f"edge from {(row, column)} leaves trace board")
            neighbor_shape = rows[neighbor[0]][neighbor[1]]
            test_case.assertIn(opposite, SHAPE_EDGES[neighbor_shape])
            neighbors.add(neighbor)
        test_case.assertEqual(2, len(neighbors))
        graph[(row, column)] = neighbors

    seen = set()
    pending = [next(iter(traces))]
    while pending:
        vertex = pending.pop()
        if vertex in seen:
            continue
        seen.add(vertex)
        pending.extend(graph[vertex] - seen)
    test_case.assertEqual(traces, seen, "repair contains disconnected loops")


def score_oracle(repaired):
    rows = parse_oracle_grid(repaired)
    return sum(
        SHAPE_COSTS[shape] * (1 + row + 1000 * column)
        for row, line in enumerate(rows)
        for column, shape in enumerate(line)
        if shape != "#"
    )


def small_hamiltonian_repairs(text, limit=3):
    """Enumerate distinct small-board repairs via Hamiltonian-cycle paths."""
    rows = parse_oracle_grid(text)
    height = len(rows)
    width = len(rows[0])
    vertices = [
        (row, column)
        for row in range(height)
        for column in range(width)
        if rows[row][column] != "#"
    ]
    if not vertices:
        return set()
    if len(vertices) > 16:
        raise ValueError("small-board oracle is intentionally limited to 16 trace tiles")

    vertex_set = set(vertices)
    start = vertices[0]

    def direction(first, second):
        dr = second[0] - first[0]
        dc = second[1] - first[1]
        for name, (step_row, step_column, _) in STEPS.items():
            if (dr, dc) == (step_row, step_column):
                return name
        raise AssertionError("oracle path used a non-adjacent edge")

    def edge_allowed(first, second):
        first_symbol = rows[first[0]][first[1]]
        second_symbol = rows[second[0]][second[1]]
        outgoing = direction(first, second)
        incoming = STEPS[outgoing][2]
        return (
            (first_symbol == "." or outgoing in SHAPE_EDGES[first_symbol])
            and (second_symbol == "." or incoming in SHAPE_EDGES[second_symbol])
        )

    neighbors = {
        vertex: tuple(
            candidate
            for dr, dc, _ in STEPS.values()
            if (candidate := (vertex[0] + dr, vertex[1] + dc)) in vertex_set
            and edge_allowed(vertex, candidate)
        )
        for vertex in vertices
    }
    repairs = set()
    stack = [(start, (start,), frozenset((start,)))]
    while stack and len(repairs) < limit:
        current, path, visited = stack.pop()
        if len(path) == len(vertices):
            if start not in neighbors[current] or not edge_allowed(current, start):
                continue
            cycle = path + (start,)
            edge_directions = {vertex: set() for vertex in vertices}
            for first, second in zip(cycle, cycle[1:]):
                outgoing = direction(first, second)
                edge_directions[first].add(outgoing)
                edge_directions[second].add(STEPS[outgoing][2])
            if any(len(edges) != 2 for edges in edge_directions.values()):
                continue
            candidate_rows = [list(row) for row in rows]
            valid = True
            for vertex, edges in edge_directions.items():
                shape = EDGE_TO_SHAPE.get(frozenset(edges))
                original = rows[vertex[0]][vertex[1]]
                if shape is None or (original != "." and original != shape):
                    valid = False
                    break
                candidate_rows[vertex[0]][vertex[1]] = shape
            if valid:
                repairs.add("\n".join("".join(row) for row in candidate_rows))
            continue

        previous = path[-2] if len(path) > 1 else None
        current_symbol = rows[current[0]][current[1]]
        candidates = []
        for candidate in neighbors[current]:
            if candidate in visited:
                continue
            if current_symbol != "." and previous is not None:
                used = direction(current, previous)
                if direction(current, candidate) not in SHAPE_EDGES[current_symbol] - {used}:
                    continue
            candidates.append(candidate)
        for candidate in reversed(candidates):
            stack.append((candidate, path + (candidate,), visited | {candidate}))
    return repairs


def part2_contract_available():
    if not CONTRACT_AVAILABLE:
        return False
    try:
        module = load_day9()
    except Exception:
        return False
    return all(callable(getattr(module, name, None)) for name in ("repair_part2", "solve_part2"))


PART2_CONTRACT_AVAILABLE = part2_contract_available()


class MissingPart2SolverRedGate(unittest.TestCase):
    def test_day9_part2_contract_exists(self):
        self.assertTrue(
            PART2_CONTRACT_AVAILABLE,
            "RED: add repair_part2(text) and solve_part2(text); dependent Part 2 tests are skipped until both APIs exist",
        )


@unittest.skipUnless(PART2_CONTRACT_AVAILABLE, "dependent on the missing Day 9 Part 2 contract")
class Day9Part2ContractTests(unittest.TestCase):
    def assert_fixed_traces_preserved(self, original, repaired):
        original_rows = parse_oracle_grid(original)
        repaired_rows = parse_oracle_grid(repaired)
        self.assertEqual(len(original_rows), len(repaired_rows))
        for row, line in enumerate(original_rows):
            self.assertEqual(len(line), len(repaired_rows[row]))
            for column, symbol in enumerate(line):
                if symbol != ".":
                    self.assertEqual(symbol, repaired_rows[row][column])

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

    def test_public_sample_1_has_exact_unique_full_repair_and_score(self):
        module = load_day9()
        repaired = module.repair_part2(OFFICIAL_SAMPLE_1)
        self.assertEqual(PART2_SAMPLE_1_REPAIRED, repaired)
        self.assertEqual(662_985, module.solve_part2(OFFICIAL_SAMPLE_1))
        self.assert_fixed_traces_preserved(OFFICIAL_SAMPLE_1, repaired)
        self.assertNotIn(".", repaired)
        assert_single_loop(self, repaired)

    def test_public_sample_3_has_exact_unique_full_repair_and_score(self):
        module = load_day9()
        repaired = module.repair_part2(OFFICIAL_SAMPLE_3)
        self.assertEqual(PART2_SAMPLE_3_REPAIRED, repaired)
        self.assertEqual(2_663_193, module.solve_part2(OFFICIAL_SAMPLE_3))
        self.assert_fixed_traces_preserved(OFFICIAL_SAMPLE_3, repaired)
        self.assertNotIn(".", repaired)
        assert_single_loop(self, repaired)

    def test_fully_repaired_single_loop_is_legal_and_idempotent(self):
        text = "F-7\n|#|\nL-J"
        module = load_day9()
        self.assertEqual(text, module.repair_part2(text))
        self.assertEqual(50_104, module.solve_part2(text))
        assert_single_loop(self, text)

    def test_tiny_fully_damaged_board_has_unique_oracle_completion(self):
        text = "..\n.."
        expected = "F7\nLJ"
        self.assertEqual({expected}, small_hamiltonian_repairs(text))
        module = load_day9()
        self.assertEqual(expected, module.repair_part2(text))
        self.assertEqual(score_oracle(expected), module.solve_part2(text))
        assert_single_loop(self, expected)

    def test_ambiguous_four_by_four_is_rejected(self):
        text = "....\n....\n....\n...."
        oracle_repairs = small_hamiltonian_repairs(text, limit=2)
        self.assertEqual(2, len(oracle_repairs), "independent oracle must witness ambiguity")
        module = load_day9()
        with self.assertRaises(ValueError):
            module.repair_part2(text)
        with self.assertRaises(ValueError):
            module.solve_part2(text)

    def test_fixed_disconnected_loops_are_rejected(self):
        text = "F7#F7\nLJ#LJ"
        self.assertEqual(set(), small_hamiltonian_repairs(text))
        module = load_day9()
        with self.assertRaises(ValueError):
            module.repair_part2(text)
        with self.assertRaises(ValueError):
            module.solve_part2(text)

    def test_premature_fixed_subcycle_cannot_omit_other_traces(self):
        text = "F7..\nLJ..\n....\n...."
        self.assertEqual(set(), small_hamiltonian_repairs(text))
        module = load_day9()
        with self.assertRaises(ValueError):
            module.repair_part2(text)
        with self.assertRaises(ValueError):
            module.solve_part2(text)

    def test_obstruction_only_has_no_part2_loop_but_part1_stays_zero(self):
        module = load_day9()
        self.assertEqual("#", module.repair("#"))
        self.assertEqual(0, module.solve("#"))
        with self.assertRaises(ValueError):
            module.repair_part2("#")
        with self.assertRaises(ValueError):
            module.solve_part2("#")

    def test_part2_rejects_the_same_malformed_inputs_as_part1(self):
        malformed = (
            "",
            "\n",
            "F7\nL",
            "F7\nLJ\n\n",
            "F7\nLJ\n ",
            "F 7\nL-J",
            "F\t7\nL-J",
            "F?7\nL-J",
            "f-7\nL-J",
        )
        module = load_day9()
        for text in malformed:
            with self.subTest(text=repr(text)):
                with self.assertRaises(ValueError):
                    module.repair_part2(text)
                with self.assertRaises(ValueError):
                    module.solve_part2(text)

    def test_part2_accepts_crlf_and_one_final_newline(self):
        module = load_day9()
        crlf = "..\r\n..\r\n"
        self.assertEqual("F7\nLJ", module.repair_part2(crlf))
        self.assertEqual(score_oracle("F7\nLJ"), module.solve_part2(crlf))

    def test_deep_long_narrow_loop_does_not_depend_on_python_recursion(self):
        width = sys.getrecursionlimit() + 100
        text = "F" + "-" * (width - 2) + "7\nL" + "-" * (width - 2) + "J"
        damaged = "." * width + "\n" + "." * width
        module = load_day9()
        self.assertEqual(text, module.repair_part2(damaged))
        self.assertEqual(score_oracle(text), module.solve_part2(damaged))
        assert_single_loop(self, text)

    def test_main_and_cli_support_explicit_part2_without_changing_part1_default(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "sample.txt"
            input_path.write_text(OFFICIAL_SAMPLE_1, encoding="ascii")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                result = load_day9().main(["--part", "2", str(input_path)])
            completed = self.run_cli(DAY9_PATH, "--part", "2", input_path)
        self.assertEqual(0, result)
        self.assertEqual("Part 2: 662985\n", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())
        self.assertEqual(0, completed.returncode, completed.stderr)
        self.assertEqual("Part 2: 662985\n", completed.stdout)
        self.assertEqual("", completed.stderr)

    def test_cli_part2_default_path_is_script_relative(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            isolated_year = root / "isolated" / "2026"
            resources = isolated_year / "resources"
            unrelated = root / "unrelated"
            resources.mkdir(parents=True)
            unrelated.mkdir()
            isolated_script = isolated_year / "day9.py"
            shutil.copyfile(DAY9_PATH, isolated_script)
            (resources / "day9_input.txt").write_text(OFFICIAL_SAMPLE_1, encoding="ascii")
            completed = self.run_cli(isolated_script, "--part", "2", cwd=unrelated)
        self.assertEqual(0, completed.returncode, completed.stderr)
        self.assertEqual("Part 2: 662985\n", completed.stdout)
        self.assertEqual("", completed.stderr)

    def test_cli_rejects_invalid_part_without_traceback(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "sample.txt"
            input_path.write_text(OFFICIAL_SAMPLE_1, encoding="ascii")
            completed = self.run_cli(DAY9_PATH, "--part", "3", input_path)
        self.assert_friendly_error(completed)

    def test_full_board_closing_edge_regression_has_unique_repair(self):
        text = ".--7\n....\n.J.."
        expected = "F--7\n|F7|\nLJLJ"
        self.assertEqual({expected}, small_hamiltonian_repairs(text, limit=2))

        module = load_day9()
        repaired = module.repair_part2(text)
        self.assertEqual(expected, repaired)
        self.assertEqual(score_oracle(expected), module.solve_part2(text))
        self.assert_fixed_traces_preserved(text, repaired)
        assert_single_loop(self, repaired)

    def test_small_obstruction_masks_match_hamiltonian_oracle(self):
        module = load_day9()
        dimensions = ((2, 2), (2, 3), (2, 4), (3, 3))
        classifications = {0: 0, 1: 0, 2: 0}

        for height, width in dimensions:
            cell_count = height * width
            for obstruction_mask in range(1 << cell_count):
                text = "\n".join(
                    "".join(
                        "#" if obstruction_mask & (1 << (row * width + column)) else "."
                        for column in range(width)
                    )
                    for row in range(height)
                )
                oracle_repairs = small_hamiltonian_repairs(text, limit=2)
                solution_count = len(oracle_repairs)
                classifications[solution_count] += 1

                with self.subTest(
                    height=height,
                    width=width,
                    obstruction_mask=obstruction_mask,
                    solution_count=solution_count,
                ):
                    if solution_count == 1:
                        self.assertEqual(
                            next(iter(oracle_repairs)),
                            module.repair_part2(text),
                        )
                    else:
                        with self.assertRaises(ValueError):
                            module.repair_part2(text)

        expected_total = sum(1 << (height * width) for height, width in dimensions)
        self.assertEqual(expected_total, sum(classifications.values()))


if __name__ == "__main__":
    unittest.main()
