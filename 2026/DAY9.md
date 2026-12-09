# Day 9: Trace repair

`day9.py` implements both parts of Advent of Code 2026 Day 9 using only the Python standard library.

## Usage

```text
python 2026/day9.py [--part {1,2}] [input_path]
```

Part 1 is the default. When `input_path` is omitted, the program reads `resources/day9_input.txt` relative to `day9.py`, so it does not depend on the current working directory. Successful execution prints `Part 1: <answer>` or `Part 2: <answer>`. File, decoding, malformed-grid, inconsistent-board, impossible-loop, and ambiguous-loop errors produce a concise message on standard error and a nonzero exit status.

The module is import-safe and exposes:

- `repair(text) -> str`: returns the repaired grid with LF separators and no trailing newline.
- `solve(text) -> int`: returns the Part 1 score.
- `repair_part2(text) -> str`: returns the unique full single-loop repair.
- `solve_part2(text) -> int`: returns the Part 2 score.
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

## Part 2 global repair

Part 2 treats every non-`#` cell as a trace tile and requires all of them to form one reciprocal closed loop while preserving every supplied shape. It models each possible orthogonal connection as an edge with present, absent, or undecided state. Degree-two rules force edges whenever a tile has only enough remaining choices and reject over- or under-constrained tiles.

A disjoint-set structure tracks components of forced edges. An undecided edge within a forced path component is removed because selecting it would close a proper subcycle; an already forced proper subcycle is rejected. Closing a cycle is permitted only when it spans all trace tiles. The solver also rejects states whose non-absent edges can no longer connect the board. These rules are reapplied to a fixed point and solve large narrow and typical puzzle boards without recursive traversal.

If propagation leaves choices, an explicit stack performs exact binary edge search. Search continues until exhaustion or two distinct repairs are found. Zero repairs is impossible and two repairs is ambiguous, so both cases raise `ValueError`; only one repair is returned and scored.

## Complexity and limitation

For Part 1, let `N` be the number of grid cells. Because the six shape candidates and four directions are fixed constants, each domain can shrink only a constant number of times and each change queues only a constant number of neighbors. Running time and memory use are therefore both `O(N)` in the grid size.

The Part 1 result is the local reciprocal-consistency fixed point, not a speculative or globally searched completion. Therefore a tile can remain `.` even if additional global assumptions could select one complete board.

Part 2 uses `O(N)` storage per active search state. Its propagation passes are polynomial and each edge changes state at most once, but rebuilding connectivity information can make the current implementation quadratic in the worst propagation pattern. Exact search is exponential in the worst case because Hamiltonian-cycle uniqueness is a global constraint. No global linear-time claim is made; degree and no-premature-loop propagation are intended to eliminate branching on puzzle-sized constrained inputs.