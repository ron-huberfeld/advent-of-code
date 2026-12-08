"""Advent of Code 2026 Day 8: Word Pass."""

import argparse
from math import isqrt
from pathlib import Path
import re
import sys


_FIELD_NAMES = {"Seed", "Password start", "Password length"}
_DECIMAL = re.compile(r"[0-9]+")
_SEED = re.compile(r"[a-z]+")
_PART2_START_OFFSET = 100_000_000_000_000


def _parse(text: str) -> tuple[str, int, int]:
    fields: dict[str, str] = {}

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        label, separator, value = line.partition(":")
        if not separator or label not in _FIELD_NAMES:
            raise ValueError(f"malformed or unknown field: {line!r}")
        if label in fields:
            raise ValueError(f"duplicate field: {label}")
        fields[label] = value.strip()

    missing = _FIELD_NAMES - fields.keys()
    if missing:
        raise ValueError(f"missing field(s): {', '.join(sorted(missing))}")

    seed = fields["Seed"]
    start_text = fields["Password start"]
    length_text = fields["Password length"]

    if _SEED.fullmatch(seed) is None:
        raise ValueError("Seed must contain one or more ASCII lowercase letters")
    if _DECIMAL.fullmatch(start_text) is None or int(start_text) == 0:
        raise ValueError("Password start must be a positive decimal integer")
    if _DECIMAL.fullmatch(length_text) is None:
        raise ValueError("Password length must be a nonnegative decimal integer")

    return seed, int(start_text), int(length_text)


def solve(text: str) -> str:
    """Return the requested Part 1 password from the puzzle input."""
    seed, start, length = _parse(text)
    if length == 0:
        return ""

    required_length = start - 1 + length
    characters = list(seed)
    step = 1

    while len(characters) < required_length:
        source_start = step - 1
        source_end = source_start + step
        if source_end > len(characters):
            raise ValueError("source slice extends beyond the string before this step")
        characters.extend(reversed(characters[source_start:source_end]))
        step += 1

    return "".join(characters[start - 1 : required_length])


def _generated_length(seed_length: int, completed_steps: int) -> int:
    return seed_length + completed_steps * (completed_steps + 1) // 2


def _character_at(seed: str, position: int) -> str:
    """Resolve a one-based position by following its append ancestry."""
    seed_length = len(seed)

    while position > seed_length:
        distance = position - seed_length
        step = (isqrt(1 + 8 * distance) - 1) // 2

        while _generated_length(seed_length, step) < position:
            step += 1
        while step > 1 and _generated_length(seed_length, step - 1) >= position:
            step -= 1

        previous_length = _generated_length(seed_length, step - 1)
        appended_offset = position - previous_length
        position = 2 * step - appended_offset

    return seed[position - 1]


def solve_part2(text: str) -> str:
    """Return the Part 2 password without materializing the extended word."""
    seed, start, length = _parse(text)
    if length == 0:
        return ""
    if len(seed) == 1:
        raise ValueError("source slice extends beyond the string before this step")

    adjusted_start = start + _PART2_START_OFFSET
    return "".join(
        _character_at(seed, position)
        for position in range(adjusted_start, adjusted_start + length)
    )


def main(argv: list[str] | None = None) -> int:
    """Run the command-line interface for either puzzle part."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--part", choices=("1", "2"), default="1")
    parser.add_argument("input_path", nargs="?")
    arguments = parser.parse_args(sys.argv[1:] if argv is None else argv)

    input_path = (
        Path(arguments.input_path)
        if arguments.input_path is not None
        else Path(__file__).resolve().parent / "resources" / "day8_input.txt"
    )

    try:
        puzzle_input = input_path.read_text(encoding="utf-8")
        solver = solve if arguments.part == "1" else solve_part2
        password = solver(puzzle_input)
    except (OSError, UnicodeError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(f"Part {arguments.part}: {password}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
