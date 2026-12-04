"""Advent of Code 2026 Day 4: shortest repeating printer instructions."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence


COLORS = frozenset("roygbv")
VALID_CHARACTERS = COLORS | {"?"}
DEFAULT_INPUT_PATH = Path(__file__).resolve().parent / "resources" / "day4_input.txt"


def minimum_instructions(barcode: str) -> int:
    """Return the shortest repeating instruction sequence compatible with barcode."""
    if not barcode or any(character not in VALID_CHARACTERS for character in barcode):
        raise ValueError("invalid barcode: expected one or more characters from roygbv?")

    for period in range(1, len(barcode) + 1):
        residues: list[str | None] = [None] * period
        compatible = True

        for index, character in enumerate(barcode):
            if character == "?":
                continue

            residue = index % period
            assigned = residues[residue]
            if assigned is None:
                residues[residue] = character
            elif assigned != character:
                compatible = False
                break

        if compatible:
            return period

    raise AssertionError("the full barcode length is always a compatible period")


def solve(text: str) -> int:
    """Return the sum of minimum instruction lengths for all input barcodes."""
    if text == "":
        return 0

    normalized = text.replace("\r\n", "\n")
    if "\r" in normalized:
        raise ValueError("invalid input: bare carriage returns are not allowed")
    if normalized.endswith("\n"):
        normalized = normalized[:-1]

    barcodes = normalized.split("\n")
    if any(not barcode for barcode in barcodes):
        raise ValueError("invalid input: blank rows are not allowed")

    return sum(minimum_instructions(barcode) for barcode in barcodes)


def solve_part2(text: str) -> int:
    """Return the minimum instruction length after joining all input rows."""
    normalized = text.replace("\r\n", "\n")
    if "\r" in normalized:
        raise ValueError("invalid input: bare carriage returns are not allowed")

    barcode = normalized.replace("\n", "")
    if not barcode:
        return 0

    return minimum_instructions(barcode)


def main(argv: Sequence[str] | None = None) -> int:
    """Read an input file, print the selected answer, and return a success status."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--part",
        choices=(1, 2),
        default=1,
        type=int,
        help="puzzle part to solve (default: 1)",
    )
    parser.add_argument(
        "input_path",
        nargs="?",
        type=Path,
        default=DEFAULT_INPUT_PATH,
        help="input file (default: resources/day4_input.txt beside this script)",
    )
    arguments = parser.parse_args(argv)

    try:
        text = arguments.input_path.read_text(encoding="utf-8")
        answer = solve(text) if arguments.part == 1 else solve_part2(text)
    except (OSError, UnicodeError) as error:
        parser.error(f"could not read {arguments.input_path}: {error}")
    except ValueError as error:
        parser.error(str(error))

    print(f"Part {arguments.part}: {answer}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
