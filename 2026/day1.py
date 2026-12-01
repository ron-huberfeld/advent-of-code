"""Advent of Code 2026, Day 1."""

from __future__ import annotations

import argparse
from collections import Counter
from math import prod
from pathlib import Path
from typing import Sequence

DEFAULT_INPUT = Path(__file__).resolve().parent / "resources" / "day1_input.txt"


def parse_ids(text: str) -> list[int]:
    """Parse newline-delimited integer container IDs, ignoring blank lines."""
    container_ids: list[int] = []
    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        try:
            container_ids.append(int(line))
        except ValueError as exc:
            raise ValueError(
                f"line {line_number}: expected an integer container ID, got {raw_line!r}"
            ) from exc
    return container_ids


def solve(text: str) -> int:
    """Return the product of the three distinct most-frequent container IDs."""
    frequencies = Counter(parse_ids(text))
    if len(frequencies) < 3:
        raise ValueError("at least three unique container IDs are required")

    ranked = frequencies.most_common()
    if len(ranked) > 3 and ranked[2][1] == ranked[3][1]:
        raise ValueError(
            "ambiguous third place: the third and fourth container IDs have equal frequency"
        )

    return prod(container_id for container_id, _ in ranked[:3])


def solve_part2(text: str) -> int:
    """Return the product of the three distinct least-frequent container IDs."""
    frequencies = Counter(parse_ids(text))
    if len(frequencies) < 3:
        raise ValueError("at least three unique container IDs are required")

    ranked = sorted(frequencies.items(), key=lambda item: item[1])
    if len(ranked) > 3 and ranked[2][1] == ranked[3][1]:
        raise ValueError(
            "ambiguous third place: the third and fourth container IDs have equal frequency"
        )

    return prod(container_id for container_id, _ in ranked[:3])


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "input_path",
        nargs="?",
        type=Path,
        default=DEFAULT_INPUT,
        help=f"input file (default: {DEFAULT_INPUT})",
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
        answer = solve(text) if args.part == 1 else solve_part2(text)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    print(f"Part {args.part}: {answer}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
