import contextlib
import importlib.util
import io
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


YEAR_DIR = Path(__file__).resolve().parents[1]
DAY6_PATH = YEAR_DIR / "day6.py"

OFFICIAL_EXAMPLE = """\
7-8
6-9,8
1-4,6
5-7,6,2
9-2,4
3-1
8-3
"""


def load_day6():
    module_name = "aoc_2026_day6_under_test"
    spec = importlib.util.spec_from_file_location(module_name, DAY6_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {DAY6_PATH}")
    module = importlib.util.module_from_spec(spec)
    with mock.patch.dict(sys.modules, {module_name: module}):
        spec.loader.exec_module(module)
    return module


def grid_edges(size, labels):
    edges = []
    for row in range(size):
        for column in range(size):
            index = row * size + column
            if column + 1 < size:
                edges.append((labels[index], labels[index + 1]))
            if row + 1 < size:
                edges.append((labels[index], labels[index + size]))
    return edges


def shuffled_grid_case(size, seed):
    rng = random.Random(seed)
    labels = [1_000 + 17 * index for index in range(size * size)]
    rng.shuffle(labels)
    edges = grid_edges(size, labels)
    rng.shuffle(edges)

    declarations = {}
    for left, right in edges:
        source, neighbour = (left, right) if rng.randrange(2) else (right, left)
        declarations.setdefault(source, []).append(neighbour)

    lines = []
    for source, neighbours in declarations.items():
        rng.shuffle(neighbours)
        lines.append(f"{source}-" + ",".join(map(str, neighbours)))
    rng.shuffle(lines)
    return "\n".join(lines) + "\n", labels[(size * size) // 2]


def render_edges(edges):
    declarations = {}
    for left, right in edges:
        declarations.setdefault(left, []).append(right)
    return "\n".join(
        f"{source}-" + ",".join(map(str, neighbours))
        for source, neighbours in declarations.items()
    )


class MissingSolverRedGate(unittest.TestCase):
    def test_solver_module_exists(self):
        self.assertTrue(DAY6_PATH.is_file(), "RED: implement 2026/day6.py")


@unittest.skipUnless(DAY6_PATH.is_file(), "dependent on the missing Day 6 solver")
class Day6ContractTests(unittest.TestCase):
    def test_import_is_safe_and_silent(self):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            module = load_day6()
        self.assertTrue(callable(module.parse_connections))
        self.assertTrue(callable(module.solve))
        self.assertTrue(callable(module.main))
        self.assertEqual("", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())

    def test_official_example_parses_as_an_undirected_graph(self):
        module = load_day6()
        self.assertEqual(
            {
                1: {3, 4, 6},
                2: {5, 9},
                3: {1, 8},
                4: {1, 9},
                5: {2, 6, 7},
                6: {1, 5, 8, 9},
                7: {5, 8},
                8: {3, 6, 7},
                9: {2, 4, 6},
            },
            module.parse_connections(OFFICIAL_EXAMPLE),
        )

    def test_official_example_finds_six(self):
        self.assertEqual(6, load_day6().solve(OFFICIAL_EXAMPLE))

    def test_surrounding_whitespace_crlf_and_final_newline_are_accepted(self):
        text = "  7-8  \r\n\t6-9,8\t\r\n 1-4,6 \r\n 5-7,6,2\r\n9-2,4\r\n3-1\r\n8-3\r\n"
        self.assertEqual(6, load_day6().solve(text))

    def test_permuted_odd_grids_with_asymmetric_declarations(self):
        module = load_day6()
        for size, seed in ((3, 603), (5, 605), (7, 607)):
            with self.subTest(size=size, seed=seed):
                text, expected_centre = shuffled_grid_case(size, seed)
                self.assertEqual(expected_centre, module.solve(text))

    def test_random_relabels_and_declaration_orders_are_stable(self):
        module = load_day6()
        for seed in range(10):
            with self.subTest(seed=seed):
                text, expected_centre = shuffled_grid_case(5, seed)
                self.assertEqual(expected_centre, module.solve(text))

    def test_node_seen_only_as_a_neighbour_is_retained(self):
        module = load_day6()
        labels = [101, 211, 307, 419, 503, 617, 709, 823, 907]
        edges = grid_edges(3, labels)
        text = render_edges((min(a, b), max(a, b)) for a, b in edges)
        graph = module.parse_connections(text)
        self.assertNotIn(907, {int(line.split("-", 1)[0]) for line in text.splitlines()})
        self.assertIn(907, graph)
        self.assertEqual(503, module.solve(text))

    def test_duplicate_and_reverse_wire_mentions_are_idempotent(self):
        module = load_day6()
        text, expected_centre = shuffled_grid_case(3, 661)
        first_line = text.splitlines()[0]
        source_text, neighbours_text = first_line.split("-", 1)
        neighbour_text = neighbours_text.split(",", 1)[0]
        augmented = text + first_line + "\n" + f"{neighbour_text}-{source_text}\n"
        self.assertEqual(module.parse_connections(text), module.parse_connections(augmented))
        self.assertEqual(expected_centre, module.solve(augmented))

    def test_malformed_connection_syntax_is_rejected(self):
        malformed = (
            "",
            "   ",
            "1",
            "1-",
            "-1",
            "1-2,",
            "1-,2",
            "1-2,,3",
            "1--2",
            "1-2-3",
            "one-2",
            "1-two",
            "+1-2",
            "1-+2",
            "0-1",
            "1-0",
            "-1-2",
            "1--2",
            "1-1",
            "1-2  ,3",
            "1-2, 3",
            "1 -2",
            "1- 2",
            "1-2\n\n2-3",
        )
        module = load_day6()
        for text in malformed:
            with self.subTest(text=repr(text)):
                with self.assertRaises(ValueError):
                    module.parse_connections(text)

    def test_disconnected_graph_is_rejected(self):
        labels = list(range(101, 110))
        edges = grid_edges(3, labels)
        disconnected = [
            edge for edge in edges if edge not in ((101, 104), (102, 105), (103, 106))
        ]
        with self.assertRaises(ValueError):
            load_day6().solve(render_edges(disconnected))

    def test_non_square_node_count_is_rejected(self):
        with self.assertRaises(ValueError):
            load_day6().solve("101-203\n203-307\n307-409\n409-503\n503-601\n")

    def test_even_sided_grid_is_rejected(self):
        labels = [1_003 + 11 * index for index in range(16)]
        with self.assertRaises(ValueError):
            load_day6().solve(render_edges(grid_edges(4, labels)))

    def test_degree_preserving_wrong_wiring_is_rejected(self):
        labels = list(range(101, 110))
        edges = set(tuple(sorted(edge)) for edge in grid_edges(3, labels))
        edges.remove((101, 102))
        edges.remove((105, 108))
        edges.add((101, 105))
        edges.add((102, 108))
        with self.assertRaises(ValueError):
            load_day6().solve(render_edges(sorted(edges)))

    def test_main_accepts_explicit_input_and_returns_zero(self):
        text, expected_centre = shuffled_grid_case(3, 677)
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "public-input.txt"
            input_path.write_text(text, encoding="utf-8")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                result = load_day6().main([str(input_path)])
        self.assertEqual(0, result)
        self.assertEqual(f"Part 1: {expected_centre}\n", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())

    def test_cli_explicit_path_works_from_an_unrelated_directory(self):
        text, expected_centre = shuffled_grid_case(3, 683)
        with tempfile.TemporaryDirectory() as temporary_directory:
            temporary_path = Path(temporary_directory)
            input_path = temporary_path / "public-input.txt"
            working_directory = temporary_path / "unrelated"
            working_directory.mkdir()
            input_path.write_text(text, encoding="utf-8")
            completed = subprocess.run(
                [sys.executable, str(DAY6_PATH), str(input_path)],
                cwd=working_directory,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(0, completed.returncode, completed.stderr)
        self.assertEqual(f"Part 1: {expected_centre}\n", completed.stdout)
        self.assertEqual("", completed.stderr)

    def test_cli_default_path_is_relative_to_the_script(self):
        text, expected_centre = shuffled_grid_case(3, 691)
        with tempfile.TemporaryDirectory() as temporary_directory:
            temporary_path = Path(temporary_directory)
            script_directory = temporary_path / "copied-solver"
            resources_directory = script_directory / "resources"
            unrelated_directory = temporary_path / "unrelated"
            resources_directory.mkdir(parents=True)
            unrelated_directory.mkdir()
            copied_script = script_directory / "day6.py"
            shutil.copy2(DAY6_PATH, copied_script)
            (resources_directory / "day6_input.txt").write_text(text, encoding="utf-8")
            completed = subprocess.run(
                [sys.executable, str(copied_script)],
                cwd=unrelated_directory,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(0, completed.returncode, completed.stderr)
        self.assertEqual(f"Part 1: {expected_centre}\n", completed.stdout)
        self.assertEqual("", completed.stderr)

    def test_cli_missing_input_has_nonzero_diagnostic_without_traceback(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            missing_path = Path(temporary_directory) / "missing.txt"
            completed = subprocess.run(
                [sys.executable, str(DAY6_PATH), str(missing_path)],
                cwd=temporary_directory,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertNotEqual(0, completed.returncode)
        self.assertTrue(completed.stderr.strip())
        self.assertNotIn("Traceback", completed.stderr)
        self.assertEqual("", completed.stdout)

    def test_cli_invalid_input_has_nonzero_diagnostic_without_traceback(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "invalid.txt"
            input_path.write_text("1-1\n", encoding="utf-8")
            completed = subprocess.run(
                [sys.executable, str(DAY6_PATH), str(input_path)],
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
