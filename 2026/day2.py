"""Advent of Code 2026 Day 2."""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from typing import Sequence


COLORS = "roygbv"


def _parse_program(text: str) -> str:
    program = text.strip()
    if any(color not in COLORS for color in program):
        raise ValueError("invalid color program")
    return program


def solve(text: str) -> int:
    """Return the Part 1 forward distance in instruction order."""
    program = _parse_program(text)

    current = 0
    distance = 0
    for color in program:
        target = COLORS.index(color)
        distance += (target - current) % len(COLORS) or len(COLORS)
        current = target
    return distance


def solve_part2(text: str) -> int:
    """Return the distance when greedily choosing the furthest instruction."""
    remaining = Counter(_parse_program(text))
    current = 0
    distance = 0

    for _ in range(sum(remaining.values())):
        for steps in range(len(COLORS), 0, -1):
            target = (current + steps) % len(COLORS)
            color = COLORS[target]
            if remaining[color]:
                remaining[color] -= 1
                current = target
                distance += steps
                break

    return distance


def main(argv: Sequence[str] | None = None) -> int:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "--part",
        type=int,
        choices=(1, 2),
        default=1,
        help="puzzle part to solve (default: 1)",
    )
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
        solver = solve if arguments.part == 1 else solve_part2
        answer = solver(text)
    except ValueError as error:
        parser.error(str(error))

    print(f"Part {arguments.part}: {answer}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
