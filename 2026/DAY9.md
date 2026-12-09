# Day 9: Trace repair

`day9.py` implements Part 1 of Advent of Code 2026 Day 9 using only the Python standard library.

## Usage

```text
python 2026/day9.py [input_path]
```

When `input_path` is omitted, the program reads `resources/day9_input.txt` relative to `day9.py`, so it does not depend on the current working directory. Successful execution prints `Part 1: <answer>`. File, decoding, malformed-grid, and inconsistent-board errors produce a concise message on standard error and a nonzero exit status.

The module is import-safe and exposes:

- `repair(text) -> str`: returns the repaired grid with LF separators and no trailing newline.
- `solve(text) -> int`: returns the Part 1 score.
- `main(argv=None) -> int`: runs the command-line interface and returns its status.

## Input validation

A grid must be nonempty and rectangular. Its only legal symbols are `#`, `.`, `|`, `-`, `F`, `7`, `L`, and `J`. LF and CRLF line endings are accepted, as is one trailing newline. Bare carriage returns, blank rows, extra trailing blank rows, whitespace, invalid symbols, and contradictory trace constraints are rejected.

## Deduction

Each damaged `.` cell starts with the six possible degree-two trace shapes. Existing traces start with their specified singleton shape, while `#` cells have no shape. A worklist repeatedly removes a candidate whenever one of its four sides lacks a reciprocal candidate in the adjacent cell. Edges pointing outside the board or into `#` are likewise removed. Changed cells put adjacent trace cells back on the worklist, so reciprocal arc consistency is propagated to a fixed point.

A singleton domain is emitted as its forced shape. A domain with multiple locally consistent shapes remains `.`; the solver does not guess. The algorithm intentionally imposes no global single-loop requirement, so disconnected loops are valid.

The score includes both existing and uniquely deduced shapes. A shape's cost (`|=2`, `-=3`, `F=5`, `7=7`, `L=11`, `J=13`) is multiplied by:

```text
1 + zero-based row + 1000 * zero-based column
```

## Complexity and limitation

Let `N` be the number of grid cells. Because the six shape candidates and four directions are fixed constants, each domain can shrink only a constant number of times and each change queues only a constant number of neighbors. Running time and memory use are therefore both `O(N)` in the grid size.

The result is the local reciprocal-consistency fixed point, not a speculative or globally searched completion. Therefore a tile can remain `.` even if additional global assumptions could select one complete board.