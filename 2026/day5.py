"""Solve Advent of Code 2026 Day 5."""

from __future__ import annotations

import argparse
from pathlib import Path
import re
from collections.abc import Sequence


_ASCII_WHITESPACE = " \t\r\n\v\f"
_TOKEN_PATTERN = re.compile(
    r"\[(?:[0-9]+|\*[0-9]+|/[0-9]+|[0-9]+->[0-9]+|oct|bksp)\]"
)


def _validate_button(button: str) -> str:
    if not isinstance(button, str):
        raise TypeError("button must be a string")
    if _TOKEN_PATTERN.fullmatch(button) is None:
        raise ValueError(f"invalid button: {button!r}")

    operation = button[1:-1]
    if operation.startswith("/") and int(operation[1:]) == 0:
        raise ValueError("invalid division button: operand must be positive")
    return operation


def parse_buttons(text: str) -> tuple[str, ...]:
    """Parse whitespace-separated bracketed button tokens."""
    if not isinstance(text, str):
        raise TypeError("button text must be a string")

    stripped = text.strip(_ASCII_WHITESPACE)
    if not stripped:
        return ()

    buttons = tuple(re.split(f"[{re.escape(_ASCII_WHITESPACE)}]+", stripped))
    for button in buttons:
        _validate_button(button)
    return buttons


def apply_button(value: int, button: str) -> int:
    """Apply one validated button to a nonnegative display value."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("display value must be an integer")
    if value < 0:
        raise ValueError("display value must be nonnegative")

    operation = _validate_button(button)
    if operation == "oct":
        return int(format(value, "o"))
    if operation == "bksp":
        return int(str(value)[:-1] or "0")
    if operation.startswith("*"):
        return value * int(operation[1:])
    if operation.startswith("/"):
        return value // int(operation[1:])
    if "->" in operation:
        old, new = operation.split("->")
        replaced = str(value).replace(old, new)
        return int(replaced.lstrip("0") or "0")
    if value == 0:
        return int(operation)
    return int(f"{value}{operation}")


def apply_button_limited(value: int, button: str) -> int:
    """Apply one button on a four-digit display, ignoring overflow."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("display value must be an integer")
    if not 0 <= value <= 9_999:
        raise ValueError("display value must be between 0 and 9999")

    result = apply_button(value, button)
    return value if result > 9_999 else result


def reachable_values(text: str, presses: int = 3) -> set[int]:
    """Return distinct values reachable using at most ``presses`` buttons."""
    if isinstance(presses, bool) or not isinstance(presses, int):
        raise TypeError("presses must be an integer")
    if presses < 0:
        raise ValueError("presses must be nonnegative")

    buttons = parse_buttons(text)
    reached = {0}
    frontier = {0}

    for _ in range(presses):
        next_frontier = {
            apply_button(value, button)
            for value in frontier
            for button in buttons
        } - reached
        if not next_frontier:
            break
        reached.update(next_frontier)
        frontier = next_frontier

    return reached


def solve(text: str) -> int:
    """Return the sum of values reachable in at most three presses."""
    return sum(reachable_values(text))


def reachable_values_part2(text: str) -> set[int]:
    """Return all values reachable on the four-digit display."""
    buttons = parse_buttons(text)
    reached = {0}
    frontier = {0}

    while frontier:
        next_frontier = {
            apply_button_limited(value, button)
            for value in frontier
            for button in buttons
        } - reached
        reached.update(next_frontier)
        frontier = next_frontier

    return reached


def solve_part2(text: str) -> int:
    """Return the sum of all values reachable on the four-digit display."""
    return sum(reachable_values_part2(text))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--part",
        type=int,
        choices=(1, 2),
        default=1,
        help="puzzle part to solve (default: 1)",
    )
    parser.add_argument(
        "input_path",
        nargs="?",
        type=Path,
        default=Path(__file__).resolve().parent / "resources" / "day5_input.txt",
        help="button input file (default: resources/day5_input.txt beside this script)",
    )
    arguments = parser.parse_args(argv)

    try:
        text = arguments.input_path.read_text(encoding="utf-8")
        answer = solve(text) if arguments.part == 1 else solve_part2(text)
    except (OSError, UnicodeError, ValueError, TypeError) as error:
        parser.error(str(error))

    print(f"Part {arguments.part}: {answer}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
