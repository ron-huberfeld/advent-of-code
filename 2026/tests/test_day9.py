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


if __name__ == "__main__":
    unittest.main()
