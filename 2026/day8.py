"""Advent of Code 2026 Day 8: Word Pass, Part 1."""

from pathlib import Path
import re
import sys


_FIELD_NAMES = {"Seed", "Password start", "Password length"}
_DECIMAL = re.compile(r"[0-9]+")
_SEED = re.compile(r"[a-z]+")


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


def main(argv: list[str] | None = None) -> int:
    """Run the Part 1 command-line interface."""
    arguments = sys.argv[1:] if argv is None else argv
    if len(arguments) > 1:
        print("Error: expected at most one input path", file=sys.stderr)
        return 2

    input_path = (
        Path(arguments[0])
        if arguments
        else Path(__file__).resolve().parent / "resources" / "day8_input.txt"
    )

    try:
        puzzle_input = input_path.read_text(encoding="utf-8")
        password = solve(puzzle_input)
    except (OSError, UnicodeError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(f"Part 1: {password}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
