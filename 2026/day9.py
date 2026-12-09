"""Advent of Code 2026, Day 9: repair damaged trace shapes."""

from collections import deque
from pathlib import Path
import sys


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
VALID_SYMBOLS = frozenset("#.|-F7LJ")
ALL_SHAPES = frozenset(SHAPE_EDGES)


def _parse(text):
    """Validate and return the input as a rectangular list of rows."""
    if not isinstance(text, str):
        raise ValueError("grid input must be text")

    normalized = text.replace("\r\n", "\n")
    if "\r" in normalized:
        raise ValueError("bare carriage returns are not permitted")
    if normalized.endswith("\n"):
        normalized = normalized[:-1]

    rows = normalized.split("\n")
    if not normalized or any(not row for row in rows):
        raise ValueError("grid must contain nonempty rows")
    width = len(rows[0])
    if any(len(row) != width for row in rows):
        raise ValueError("grid must be rectangular")
    if any(character not in VALID_SYMBOLS for row in rows for character in row):
        raise ValueError("grid contains an invalid symbol")
    return rows


def _domains(text):
    """Apply reciprocal arc consistency and return rows and shape domains."""
    rows = _parse(text)
    height = len(rows)
    width = len(rows[0])
    domains = []
    work = deque()
    queued = set()

    for row_index, row in enumerate(rows):
        domain_row = []
        for column, character in enumerate(row):
            if character == "#":
                domain_row.append(None)
            elif character == ".":
                domain_row.append(ALL_SHAPES)
                work.append((row_index, column))
                queued.add((row_index, column))
            else:
                domain_row.append(frozenset((character,)))
                work.append((row_index, column))
                queued.add((row_index, column))
        domains.append(domain_row)

    while work:
        row, column = work.popleft()
        queued.remove((row, column))
        domain = domains[row][column]
        kept = set()

        for shape in domain:
            edges = SHAPE_EDGES[shape]
            for direction, (dr, dc, opposite) in STEPS.items():
                other_row = row + dr
                other_column = column + dc
                if not (0 <= other_row < height and 0 <= other_column < width):
                    if direction in edges:
                        break
                    continue

                neighbor = domains[other_row][other_column]
                if neighbor is None:
                    if direction in edges:
                        break
                    continue

                wants_edge = direction in edges
                if not any(
                    (opposite in SHAPE_EDGES[other]) == wants_edge
                    for other in neighbor
                ):
                    break
            else:
                kept.add(shape)

        revised = frozenset(kept)
        if not revised:
            raise ValueError("inconsistent board")
        if revised == domain:
            continue

        domains[row][column] = revised
        for dr, dc, _ in STEPS.values():
            other = (row + dr, column + dc)
            other_row, other_column = other
            if (
                0 <= other_row < height
                and 0 <= other_column < width
                and domains[other_row][other_column] is not None
                and other not in queued
            ):
                work.append(other)
                queued.add(other)

    return rows, domains


def repair(text):
    """Return the locally forced repairs, leaving ambiguous cells as dots."""
    rows, domains = _domains(text)
    repaired = []
    for row_index, row in enumerate(rows):
        output_row = []
        for column, character in enumerate(row):
            domain = domains[row_index][column]
            if character == "#":
                output_row.append("#")
            elif len(domain) == 1:
                output_row.append(next(iter(domain)))
            else:
                output_row.append(".")
        repaired.append("".join(output_row))
    return "\n".join(repaired)


def solve(text):
    """Return the Part 1 score for existing and uniquely deduced traces."""
    rows, domains = _domains(text)
    total = 0
    for row, line in enumerate(rows):
        for column, character in enumerate(line):
            domain = domains[row][column]
            if character != "#" and len(domain) == 1:
                shape = next(iter(domain))
                total += SHAPE_COSTS[shape] * (1 + row + 1000 * column)
    return total


def main(argv=None):
    """Read an input file, print the Part 1 answer, and return a status code."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) > 1:
        print("Error: usage: day9.py [input_path]", file=sys.stderr)
        return 2

    input_path = (
        Path(arguments[0])
        if arguments
        else Path(__file__).resolve().parent / "resources" / "day9_input.txt"
    )
    try:
        text = input_path.read_text(encoding="utf-8")
        answer = solve(text)
    except (OSError, UnicodeError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(f"Part 1: {answer}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
