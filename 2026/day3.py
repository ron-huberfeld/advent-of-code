"""Advent of Code 2026 Day 3: count grid-aligned tree-corner squares."""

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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Count grid-aligned squares with trees at all four corners."
    )
    parser.add_argument(
        "input_path",
        nargs="?",
        type=Path,
        default=DEFAULT_INPUT_PATH,
        help="input grid path (default: resources/day3_input.txt beside this script)",
    )
    args = parser.parse_args(argv)

    try:
        text = args.input_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        parser.error(f"cannot read input {args.input_path!s}: {error}")

    try:
        answer = solve(text)
    except ValueError as error:
        parser.error(f"invalid grid: {error}")

    print(f"Part 1: {answer}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
