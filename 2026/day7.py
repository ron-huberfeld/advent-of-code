"""Advent of Code 2026, Day 7: Lava Flows."""

from __future__ import annotations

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

    if not any(name == "SHOVEL" for name, _, _ in definitions):
        raise ValueError("input does not define SHOVEL")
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


def main(argv: Sequence[str] | None = None) -> int:
    """Read an input file and print the Part 1 answer."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) > 1:
        print("Error: usage: day7.py [INPUT]", file=sys.stderr)
        return 2

    input_path = (
        Path(arguments[0])
        if arguments
        else Path(__file__).resolve().parent / "resources" / "day7_input.txt"
    )
    try:
        text = input_path.read_text(encoding="utf-8")
        x, y = solve(text)
    except (OSError, UnicodeError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(f"Part 1: {x},{y}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
