import importlib.util
import itertools
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


MODULE_PATH = Path(__file__).resolve().parents[1] / "day3.py"
SPEC = importlib.util.spec_from_file_location("aoc_2026_day3", MODULE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"could not load {MODULE_PATH}")
day3 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(day3)


def square_count_oracle(grid: tuple[str, ...]) -> int:
    """Count squares by classifying every four-tree subset as a corner set."""
    trees = [
        (row, column)
        for row, line in enumerate(grid)
        for column, cell in enumerate(line)
        if cell == "#"
    ]
    count = 0
    for points in itertools.combinations(trees, 4):
        rows = {row for row, _ in points}
        columns = {column for _, column in points}
        if len(rows) != 2 or len(columns) != 2:
            continue
        top, bottom = sorted(rows)
        left, right = sorted(columns)
        if bottom - top != right - left:
            continue
        if set(points) == {
            (top, left),
            (top, right),
            (bottom, left),
            (bottom, right),
        }:
            count += 1
    return count


def all_rotation_square_count_oracle(grid: tuple[str, ...]) -> int:
    """Count four-tree subsets whose six squared distances form a square."""
    trees = [
        (row, column)
        for row, line in enumerate(grid)
        for column, cell in enumerate(line)
        if cell == "#"
    ]
    count = 0
    for points in itertools.combinations(trees, 4):
        squared_distances = sorted(
            (first[0] - second[0]) ** 2 + (first[1] - second[1]) ** 2
            for first, second in itertools.combinations(points, 2)
        )
        side_squared = squared_distances[0]
        if side_squared > 0 and squared_distances == [
            side_squared,
            side_squared,
            side_squared,
            side_squared,
            2 * side_squared,
            2 * side_squared,
        ]:
            count += 1
    return count


class SolveTests(unittest.TestCase):
    def test_official_examples(self):
        examples = {
            "#...#\n.....\n.....\n.....\n#...#": 1,
            ".#..#\n.....\n.....\n.#..#\n.....": 1,
            ".....\n.....\n.##..\n.##..\n.....": 1,
            "#.###\n.##.#\n##.##\n.#.#.\n.##.#": 1,
            "#..#\n.##.\n.##.\n#..#": 2,
            "#...#\n.....\n..#.#\n.....\n#.#.#": 2,
            "#...#..\n.......\n..#...#\n.......\n#...#..\n.......\n..#...#": 2,
            ".##..\n.##.#\n.....\n#.##.\n..##.": 2,
            "#.#.#\n.....\n#.#.#\n.....\n#.#.#": 5,
            "#####\n#####\n#####\n#####\n#####": 30,
        }
        for grid, expected in examples.items():
            with self.subTest(grid=grid):
                self.assertEqual(day3.solve(grid), expected)

    def test_empty_input_contains_no_squares(self):
        self.assertEqual(day3.solve(""), 0)

    def test_grids_smaller_than_two_by_two_contain_no_squares(self):
        for grid in (".", "#", "###", "#\n#\n#"):
            with self.subTest(grid=grid):
                self.assertEqual(day3.solve(grid), 0)

    def test_smallest_square_has_positive_side_length(self):
        self.assertEqual(day3.solve("##\n##"), 1)

    def test_non_square_rectangles_are_supported(self):
        examples = {
            "#.#.#\n.....\n#.#.#": 2,
            "#.#\n...\n#.#\n...\n#.#": 2,
            "#...#\n.....\n#...#": 0,
        }
        for grid, expected in examples.items():
            with self.subTest(grid=grid):
                self.assertEqual(day3.solve(grid), expected)

    def test_rotated_squares_are_not_counted(self):
        self.assertEqual(day3.solve(".#.\n#.#\n.#."), 0)

    def test_trees_on_edges_and_interior_do_not_change_corner_rule(self):
        self.assertEqual(day3.solve("#.#.#\n.....\n..#..\n.....\n#...#"), 1)

    def test_accepts_one_optional_final_newline(self):
        self.assertEqual(day3.solve("##\n##\n"), 1)

    def test_accepts_crlf_line_endings(self):
        self.assertEqual(day3.solve("##\r\n##\r\n"), 1)

    def test_rejects_ragged_rows(self):
        for grid in ("##\n#", "#\n##", "...\n...."):
            with self.subTest(grid=grid):
                with self.assertRaises(ValueError):
                    day3.solve(grid)

    def test_rejects_blank_interior_rows(self):
        with self.assertRaises(ValueError):
            day3.solve("##\n\n##")

    def test_rejects_whitespace_inside_grid(self):
        for grid in ("# #", "#\t#", "##\n ##", "##\n## "):
            with self.subTest(grid=grid):
                with self.assertRaises(ValueError):
                    day3.solve(grid)

    def test_rejects_characters_other_than_tree_and_empty_ground(self):
        for grid in ("x", "0", "X", "🌲"):
            with self.subTest(grid=grid):
                with self.assertRaises(ValueError):
                    day3.solve(grid)

    def test_matches_independent_oracle_for_every_three_by_three_grid(self):
        positions = tuple(itertools.product(range(3), repeat=2))
        for mask in range(1 << len(positions)):
            trees = {
                position
                for bit, position in enumerate(positions)
                if mask & (1 << bit)
            }
            grid = tuple(
                "".join("#" if (row, column) in trees else "." for column in range(3))
                for row in range(3)
            )
            text = "\n".join(grid)
            with self.subTest(mask=mask):
                self.assertEqual(day3.solve(text), square_count_oracle(grid))


class PartTwoSolveTests(unittest.TestCase):
    def test_official_examples(self):
        examples = {
            "#...#\n.....\n.....\n.....\n#...#": 1,
            ".#...\n....#\n.....\n#....\n...#.": 1,
            "..#..\n.....\n#...#\n.....\n..#..": 1,
            "....#..\n.......\n#......\n.......\n......#\n.......\n..#....": 1,
            "#..#..#\n.......\n.......\n#..#..#\n.......\n.......\n#..#..#": 6,
            "..#....\n....#..\n.#....#\n...#...\n#....#.\n..#....\n....#..": 6,
            "#.###\n.##.#\n##.##\n.#.#.\n.##.#": 5,
            "#######\n#######\n#######\n#######\n#######\n#######\n#######": 196,
        }
        for grid, expected in examples.items():
            with self.subTest(grid=grid):
                self.assertEqual(day3.solve_part2(grid), expected)

    def test_empty_input_contains_no_squares(self):
        self.assertEqual(day3.solve_part2(""), 0)

    def test_grids_with_fewer_than_four_trees_contain_no_squares(self):
        for grid in (".", "#", "###", "#\n#\n#", "#.#\n..."):
            with self.subTest(grid=grid):
                self.assertEqual(day3.solve_part2(grid), 0)

    def test_counts_axis_aligned_and_rotated_squares(self):
        self.assertEqual(day3.solve_part2("##\n##"), 1)
        self.assertEqual(day3.solve_part2(".#.\n#.#\n.#."), 1)

    def test_supports_rectangular_grids(self):
        examples = {
            "..#..\n.#.#.\n..#..": 1,
            "#.#.#\n.....\n#.#.#": 2,
            "#...#\n.....\n#...#": 0,
        }
        for grid, expected in examples.items():
            with self.subTest(grid=grid):
                self.assertEqual(day3.solve_part2(grid), expected)

    def test_reflections_preserve_square_counts(self):
        grid = (".#...", "....#", ".....", "#....", "...#.")
        reflections = (
            grid,
            tuple(row[::-1] for row in grid),
            tuple(reversed(grid)),
            tuple(row[::-1] for row in reversed(grid)),
        )
        for reflected in reflections:
            with self.subTest(grid=reflected):
                self.assertEqual(day3.solve_part2("\n".join(reflected)), 1)

    def test_each_four_corner_subset_is_counted_once(self):
        self.assertEqual(day3.solve_part2(".#.\n#.#\n.#."), 1)
        self.assertEqual(day3.solve_part2("###\n###\n###"), 6)

    def test_squares_touching_grid_boundaries_are_counted(self):
        self.assertEqual(day3.solve_part2("#.#\n...\n#.#"), 1)
        self.assertEqual(day3.solve_part2(".#.\n#.#\n.#."), 1)

    def test_accepts_one_optional_final_newline(self):
        self.assertEqual(day3.solve_part2(".#.\n#.#\n.#.\n"), 1)

    def test_accepts_crlf_line_endings(self):
        self.assertEqual(day3.solve_part2(".#.\r\n#.#\r\n.#.\r\n"), 1)

    def test_rejects_ragged_rows(self):
        for grid in ("##\n#", "#\n##", "...\n...."):
            with self.subTest(grid=grid):
                with self.assertRaises(ValueError):
                    day3.solve_part2(grid)

    def test_rejects_blank_interior_rows(self):
        with self.assertRaises(ValueError):
            day3.solve_part2("##\n\n##")

    def test_rejects_whitespace_inside_grid(self):
        for grid in ("# #", "#\t#", "##\n ##", "##\n## "):
            with self.subTest(grid=grid):
                with self.assertRaises(ValueError):
                    day3.solve_part2(grid)

    def test_rejects_characters_other_than_tree_and_empty_ground(self):
        for grid in ("x", "0", "X", "🌲"):
            with self.subTest(grid=grid):
                with self.assertRaises(ValueError):
                    day3.solve_part2(grid)

    def test_matches_independent_oracle_for_every_three_by_three_grid(self):
        positions = tuple(itertools.product(range(3), repeat=2))
        for mask in range(1 << len(positions)):
            trees = {
                position
                for bit, position in enumerate(positions)
                if mask & (1 << bit)
            }
            grid = tuple(
                "".join("#" if (row, column) in trees else "." for column in range(3))
                for row in range(3)
            )
            text = "\n".join(grid)
            with self.subTest(mask=mask):
                self.assertEqual(
                    day3.solve_part2(text), all_rotation_square_count_oracle(grid)
                )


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
            "s=importlib.util.spec_from_file_location('day3_import_check', p); "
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

    def test_reads_explicit_input_path_and_prints_part1_answer(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "sample.txt"
            input_path.write_text("##\n##\n", encoding="utf-8")
            result = self.run_cli(MODULE_PATH, str(input_path))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Part 1: 1\n")
        self.assertEqual(result.stderr, "")

    def test_default_input_is_relative_to_script_not_working_directory(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            script_directory = root / "script"
            resource_directory = script_directory / "resources"
            unrelated_directory = root / "elsewhere"
            resource_directory.mkdir(parents=True)
            unrelated_directory.mkdir()
            copied_script = script_directory / "day3.py"
            shutil.copyfile(MODULE_PATH, copied_script)
            (resource_directory / "day3_input.txt").write_text(
                "#.#\n...\n#.#\n", encoding="utf-8"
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

    def test_reports_invalid_grid_as_clean_argparse_error(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "invalid.txt"
            input_path.write_text("##\n#x\n", encoding="utf-8")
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
            input_path.write_text(".#.\n#.#\n.#.\n", encoding="utf-8")
            result = self.run_cli(MODULE_PATH, "--part", "2", str(input_path))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Part 2: 1\n")
        self.assertEqual(result.stderr, "")

    def test_part2_default_input_is_relative_to_script(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            script_directory = root / "script"
            resource_directory = script_directory / "resources"
            unrelated_directory = root / "elsewhere"
            resource_directory.mkdir(parents=True)
            unrelated_directory.mkdir()
            copied_script = script_directory / "day3.py"
            shutil.copyfile(MODULE_PATH, copied_script)
            (resource_directory / "day3_input.txt").write_text(
                ".#.\n#.#\n.#.\n", encoding="utf-8"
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
        self.assertIn("3", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
