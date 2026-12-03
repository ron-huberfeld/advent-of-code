# Advent of Code 2026 — Day 3

## Part 1

Count every grid-aligned square whose four corners contain trees (`#`). Ground
(`.`) and trees inside a square or along its edges do not affect whether the
square is counted. Rotated squares are not included.

For example:

```text
#.#
...
#.#
```

contains one square, while:

```text
.#.
#.#
.#.
```

contains none because its tree corners form a rotated square.

A fully wooded 2-by-2 grid also contains one square:

```text
##
##
```

## Algorithm

Each row is encoded as an integer bitset, with one bit per tree. For a top row
and a positive side length `d`, the bottom row must be exactly `d` rows below.
Intersecting those two row bitsets identifies columns containing trees in both
rows. Intersecting that result with itself shifted right by `d` counts pairs of
such columns exactly `d` columns apart. Each set bit in the final intersection
therefore identifies exactly one square, and every grid-aligned square is found
for its unique top row and side length.

For a grid of height `H` and width `W`, the algorithm examines
`O(H * min(H, W))` row/side-length pairs. Each intersection operates on a
`W`-bit integer, so the bit-operation cost is
`O(H * min(H, W) * ceil(W / word_size))`. The row bitsets use `O(H * W)` bits.

## Input validation

The input must be a non-empty rectangular grid when rows are present, using
only `#` and `.`. Empty input contains zero squares. CRLF line endings and one
optional final newline are accepted. Blank rows, ragged rows, whitespace, and
other characters are rejected.

## Commands

Run the contract tests:

```sh
python 2026/tests/test_day3.py
```

Run with an explicit input path:

```sh
python 2026/day3.py path/to/input.txt
```

With no argument, the script reads `2026/resources/day3_input.txt`, resolved
relative to the script rather than the current working directory:

```sh
python 2026/day3.py
```

Successful output has the form `Part 1: <answer>`. File and validation failures
are reported as clean command-line errors.
