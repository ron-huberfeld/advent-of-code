"""Advent of Code 2026, Day 7: Lava Flows."""

from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict, deque
from fractions import Fraction
from pathlib import Path
from typing import Sequence


_NAME = r"[A-Z]+"
_INTEGER = r"[+-]?[0-9]+"
_ABSOLUTE_RE = re.compile(
    rf"^(?P<name>{_NAME}) is at (?P<x>{_INTEGER}),(?P<y>{_INTEGER})$"
)
_OFFSET_RE = re.compile(
    rf"^(?P<name>{_NAME}) is (?P<x>{_INTEGER}),(?P<y>{_INTEGER}) "
    rf"from (?P<parent>{_NAME})$"
)
_MIDPOINT_RE = re.compile(
    rf"^(?P<name>{_NAME}) is between (?P<left>{_NAME}) and (?P<right>{_NAME})$"
)

Coordinate = tuple[Fraction, Fraction]
# A definition contains its destination, operation, and operation-specific arguments.
Definition = tuple[str, str, tuple[object, ...]]


def _parse(text: str) -> list[Definition]:
    """Parse and validate every declaration before any graph resolution."""
    if not isinstance(text, str):
        raise ValueError("input must be text")

    raw_lines = text.splitlines()
    if not raw_lines or all(not line.strip() for line in raw_lines):
        raise ValueError("input is empty")

    definitions: list[Definition] = []
    for line_number, raw_line in enumerate(raw_lines, start=1):
        line = raw_line.strip()
        if not line:
            raise ValueError(f"blank line at line {line_number}")

        match = _ABSOLUTE_RE.fullmatch(line)
        if match:
            coordinate = (Fraction(int(match["x"])), Fraction(int(match["y"])))
            definitions.append((match["name"], "absolute", coordinate))
            continue

        match = _OFFSET_RE.fullmatch(line)
        if match:
            arguments: tuple[object, ...] = (
                match["parent"],
                Fraction(int(match["x"])),
                Fraction(int(match["y"])),
            )
            definitions.append((match["name"], "offset", arguments))
            continue

        match = _MIDPOINT_RE.fullmatch(line)
        if match:
            definitions.append(
                (match["name"], "midpoint", (match["left"], match["right"]))
            )
            continue

        raise ValueError(f"invalid declaration at line {line_number}: {line!r}")

    return definitions


def _dependencies(definition: Definition) -> tuple[str, ...]:
    _, operation, arguments = definition
    if operation == "offset":
        return (arguments[0],)  # type: ignore[return-value]
    if operation == "midpoint":
        left, right = arguments
        if left == right:
            return (left,)  # type: ignore[return-value]
        return (left, right)  # type: ignore[return-value]
    return ()


def _evaluate(definition: Definition, known: dict[str, Coordinate]) -> Coordinate:
    _, operation, arguments = definition
    if operation == "absolute":
        x, y = arguments
        return x, y  # type: ignore[return-value]
    if operation == "offset":
        parent, dx, dy = arguments
        x, y = known[parent]  # type: ignore[index]
        return x + dx, y + dy  # type: ignore[operator, return-value]

    left, right = arguments
    left_x, left_y = known[left]  # type: ignore[index]
    right_x, right_y = known[right]  # type: ignore[index]
    return (left_x + right_x) / 2, (left_y + right_y) / 2


def solve(text: str) -> Coordinate:
    """Return SHOVEL's exact ``(x, y)`` coordinate."""
    definitions = _parse(text)
    if not any(name == "SHOVEL" for name, _, _ in definitions):
        raise ValueError("input does not define SHOVEL")
    unresolved_counts: list[int] = []
    dependents: dict[str, list[int]] = defaultdict(list)
    ready: deque[int] = deque()

    for index, definition in enumerate(definitions):
        dependencies = _dependencies(definition)
        unresolved_counts.append(len(dependencies))
        if not dependencies:
            ready.append(index)
        for dependency in dependencies:
            dependents[dependency].append(index)

    known: dict[str, Coordinate] = {}
    while ready:
        definition_index = ready.popleft()
        definition = definitions[definition_index]
        name = definition[0]
        if name in known:
            continue

        known[name] = _evaluate(definition, known)
        for dependent_index in dependents.get(name, ()):
            unresolved_counts[dependent_index] -= 1
            if unresolved_counts[dependent_index] == 0:
                ready.append(dependent_index)

    try:
        return known["SHOVEL"]
    except KeyError:
        raise ValueError("SHOVEL cannot be resolved from the supplied declarations") from None


Equation = tuple[dict[str, Fraction], Coordinate]
BasisRow = tuple[dict[str, Fraction], Coordinate]


def _add_coefficient(
    coefficients: dict[str, Fraction], name: str, amount: Fraction
) -> None:
    """Accumulate a coefficient, omitting exact cancellations."""
    total = coefficients.get(name, Fraction(0)) + amount
    if total:
        coefficients[name] = total
    else:
        coefficients.pop(name, None)


def _as_equation(definition: Definition) -> Equation:
    """Convert one declaration to a simultaneous linear constraint."""
    name, operation, arguments = definition
    coefficients: dict[str, Fraction] = {}
    _add_coefficient(coefficients, name, Fraction(1))

    if operation == "absolute":
        x, y = arguments
        return coefficients, (x, y)  # type: ignore[return-value]
    if operation == "offset":
        parent, dx, dy = arguments
        _add_coefficient(coefficients, parent, Fraction(-1))  # type: ignore[arg-type]
        return coefficients, (dx, dy)  # type: ignore[return-value]

    left, right = arguments
    _add_coefficient(coefficients, name, Fraction(1))
    _add_coefficient(coefficients, left, Fraction(-1))  # type: ignore[arg-type]
    _add_coefficient(coefficients, right, Fraction(-1))  # type: ignore[arg-type]
    return coefficients, (Fraction(0), Fraction(0))


def _subtract_row(
    coefficients: dict[str, Fraction],
    values: Coordinate,
    factor: Fraction,
    row: BasisRow,
) -> Coordinate:
    """Subtract ``factor * row`` in place and return the new right-hand side."""
    row_coefficients, row_values = row
    for name, amount in row_coefficients.items():
        _add_coefficient(coefficients, name, -factor * amount)
    return values[0] - factor * row_values[0], values[1] - factor * row_values[1]


def _build_basis(definitions: list[Definition]) -> dict[str, BasisRow]:
    """Build a deterministic sparse row-echelon basis for both coordinates."""
    basis: dict[str, BasisRow] = {}
    for definition in definitions:
        coefficients, values = _as_equation(definition)
        while coefficients:
            pivot = min(coefficients)
            if pivot in basis:
                values = _subtract_row(
                    coefficients, values, coefficients[pivot], basis[pivot]
                )
                continue

            pivot_amount = coefficients[pivot]
            coefficients = {
                name: amount / pivot_amount for name, amount in coefficients.items()
            }
            values = values[0] / pivot_amount, values[1] / pivot_amount
            basis[pivot] = coefficients, values
            break
        else:
            if values != (0, 0):
                raise ValueError("location declarations are inconsistent")
    return basis


def solve_part2(text: str) -> Coordinate:
    """Return X's unique exact coordinate under all simultaneous constraints."""
    definitions = _parse(text)
    names = {
        name
        for definition in definitions
        for name in (definition[0], *_dependencies(definition))
    }
    if "X" not in names:
        raise ValueError("input does not mention X")

    basis = _build_basis(definitions)
    coefficients = {"X": Fraction(1)}
    values: Coordinate = (Fraction(0), Fraction(0))
    while coefficients:
        pivot = min(coefficients)
        if pivot not in basis:
            raise ValueError("X does not have a unique coordinate")
        factor = coefficients[pivot]
        row_coefficients, row_values = basis[pivot]
        for name, amount in row_coefficients.items():
            _add_coefficient(coefficients, name, -factor * amount)
        values = values[0] + factor * row_values[0], values[1] + factor * row_values[1]
    return values


def main(argv: Sequence[str] | None = None) -> int:
    """Read an input file and print the selected puzzle answer."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", help="input file path")
    parser.add_argument("--part", choices=("1", "2"), default="1")
    try:
        arguments = parser.parse_args(list(sys.argv[1:] if argv is None else argv))
    except SystemExit as error:
        return error.code if isinstance(error.code, int) else 1

    input_path = (
        Path(arguments.input)
        if arguments.input
        else Path(__file__).resolve().parent / "resources" / "day7_input.txt"
    )
    try:
        text = input_path.read_text(encoding="utf-8")
        x, y = solve(text) if arguments.part == "1" else solve_part2(text)
    except (OSError, UnicodeError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(f"Part {arguments.part}: {x},{y}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
