"""Advent of Code 2026 Day 3: count tree-corner squares."""

from __future__ import annotations

import argparse
from pathlib import Path


DEFAULT_INPUT_PATH = Path(__file__).resolve().parent / "resources" / "day3_input.txt"


def _parse_grid(text: str) -> tuple[list[int], int]:
    """Validate the input grid and return its row bitsets and width."""
    if text == "":
        return [], 0

    text = text.replace("\r\n", "\n")
    if text.endswith("\n"):
        text = text[:-1]

    rows = text.split("\n")
    if any(not row for row in rows):
        raise ValueError("blank rows are not allowed")

    width = len(rows[0])
    if any(len(row) != width for row in rows):
        raise ValueError("grid rows must all have the same width")

    masks: list[int] = []
    for row in rows:
        invalid = set(row) - {"#", "."}
        if invalid:
            raise ValueError("grid may contain only '#' and '.' characters")

        mask = 0
        for column, cell in enumerate(row):
            if cell == "#":
                mask |= 1 << column
        masks.append(mask)

    return masks, width


def solve(text: str) -> int:
    """Count axis-aligned squares whose four corners are trees."""
    row_masks, width = _parse_grid(text)
    height = len(row_masks)
    if height < 2:
        return 0

    total = 0
    for top in range(height - 1):
        max_side = min(height - top - 1, width - 1)
        for side in range(1, max_side + 1):
            common_corners = row_masks[top] & row_masks[top + side]
            total += (common_corners & (common_corners >> side)).bit_count()

    return total


def solve_part2(text: str) -> int:
    """Count squares at every rotation whose four corners are trees."""
    row_masks, width = _parse_grid(text)
    trees = {
        (row, column)
        for row, mask in enumerate(row_masks)
        for column in range(width)
        if mask & (1 << column)
    }
    if len(trees) < 4:
        return 0

    points = tuple(trees)
    completed_edges = 0
    for first_index, (first_row, first_column) in enumerate(points[:-1]):
        for second_row, second_column in points[first_index + 1 :]:
            row_delta = second_row - first_row
            column_delta = second_column - first_column

            for rotation in (-1, 1):
                rotated_row = -rotation * column_delta
                rotated_column = rotation * row_delta
                if (
                    (first_row + rotated_row, first_column + rotated_column)
                    in trees
                    and (
                        second_row + rotated_row,
                        second_column + rotated_column,
                    )
                    in trees
                ):
                    completed_edges += 1

    # Each square is discovered from each of its four sides, and never from a
    # diagonal because the constructed segment is perpendicular and equal.
    return completed_edges // 4


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Count tree-corner squares for the selected puzzle part."
    )
    parser.add_argument(
        "input_path",
        nargs="?",
        type=Path,
        default=DEFAULT_INPUT_PATH,
        help="input grid path (default: resources/day3_input.txt beside this script)",
    )
    parser.add_argument(
        "--part",
        type=int,
        choices=(1, 2),
        default=1,
        help="puzzle part to solve (default: 1)",
    )
    args = parser.parse_args(argv)

    try:
        text = args.input_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        parser.error(f"cannot read input {args.input_path!s}: {error}")

    try:
        answer = solve(text) if args.part == 1 else solve_part2(text)
    except ValueError as error:
        parser.error(f"invalid grid: {error}")

    print(f"Part {args.part}: {answer}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
