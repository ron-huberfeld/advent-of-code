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

### Part 1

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

## Part 2

Part 2 counts squares at every rotation, including the grid-aligned squares
from Part 1. As before, only the four corners need to contain trees; other
cells on an edge or in the interior do not affect the count.

### Algorithm

After parsing the grid with the same validation used by Part 1, collect the
`T` tree coordinates in a set. Treat each unordered pair of trees as a
possible square edge. If its coordinate difference is `(dr, dc)`, its two
integer 90-degree rotations are `(-dc, dr)` and `(dc, -dr)`. Add each
rotated vector to both endpoints and use set membership to test whether those
two coordinates are also trees. This uses integer coordinate arithmetic only;
no lengths, angles, or floating-point comparisons are needed.

Every reported completion is a square: the added vector is perpendicular to
the candidate edge and has the same squared length. Conversely, every square
is found from each of its four edges, with exactly one of the two rotations
pointing toward its other two corners. A diagonal cannot report that square,
because the constructed segment has the diagonal's length rather than a
side's length. Dividing the completed-edge count by four therefore counts each
four-corner square exactly once, without duplicates.

There are `T * (T - 1) / 2` tree pairs and two constant-time membership checks
for each rotation, so Part 2 takes `O(T^2)` time and `O(T)` additional memory.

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

Run Part 1 (the default) with an explicit input path:

```sh
python 2026/day3.py path/to/input.txt
```

Select Part 2 with `--part 2`:

```sh
python 2026/day3.py --part 2 path/to/input.txt
```

With no argument, the script reads `2026/resources/day3_input.txt`, resolved
relative to the script rather than the current working directory:

```sh
python 2026/day3.py
```

The part flag also works with that default input:

```sh
python 2026/day3.py --part 2
```

Successful output has the form `Part 1: <answer>` or `Part 2: <answer>` for the
selected part. File and validation failures are reported as clean command-line
errors.
