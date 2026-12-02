"""Advent of Code 2026 Day 2, Part 1."""

from argparse import ArgumentParser
from pathlib import Path
from typing import Sequence


COLORS = "roygbv"


def solve(text: str) -> int:
    """Return the forward distance for a sequence of rainbow waypoints."""
    program = text.strip()
    if any(color not in COLORS for color in program):
        raise ValueError("invalid color program")

    current = 0
    distance = 0
    for color in program:
        target = COLORS.index(color)
        distance += (target - current) % len(COLORS) or len(COLORS)
        current = target
    return distance


def main(argv: Sequence[str] | None = None) -> int:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "input",
        nargs="?",
        type=Path,
        default=Path(__file__).resolve().parent / "resources" / "day2_input.txt",
        help="input file (default: resources/day2_input.txt beside this script)",
    )
    arguments = parser.parse_args(argv)

    try:
        text = arguments.input.read_text(encoding="utf-8")
    except OSError as error:
        parser.error(f"{arguments.input}: {error.strerror or error}")

    try:
        answer = solve(text)
    except ValueError as error:
        parser.error(str(error))

    print(f"Part 1: {answer}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
