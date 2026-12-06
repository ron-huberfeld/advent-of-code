# 2026 Day 6

Part 1 receives wire declarations for a network that is claimed to be a complete odd-sided square grid. Each node has a positive integer label, and a wire mentioned in either direction is undirected. The answer is the label at the grid's centre.

## Public example

```text
7-8
6-9,8
1-4,6
5-7,6,2
9-2,4
3-1
8-3
```

The centre label is `6`.

For Part 2, the same example can be anchored at `1 = (11, 20)`, `2 = (10, 22)`, and `3 = (12, 20)`. In that orientation, target light `7` is at `(12, 22)`.

## Usage

From the repository root, pass an input file explicitly:

```console
python 2026/day6.py path/to/input.txt
python 2026/day6.py --part 2 path/to/input.txt
```

With no argument, the solver reads `2026/resources/day6_input.txt`, resolved relative to the script rather than the current working directory. Successful output has this form:

```text
Part 1: 6
Part 2: x,y
```

The module is import-safe and exposes:

- `parse_connections(text) -> dict[int, set[int]]`, which parses and normalizes declarations as an undirected simple graph.
- `solve(text) -> int`, which validates the complete topology and returns the centre label.
- `solve_part2(text, target=2026, anchors=None) -> tuple[int, int]`, which validates the same topology and returns the target light's anchored coordinate. The default anchors are `1 = (47, 30)`, `2 = (29, 59)`, and `3 = (56, 35)`; callers may supply all three anchors explicitly.
- `main(argv=None) -> int`, which implements the command-line interface without raising a traceback for expected input errors.

## Algorithm

For `V` nodes, the solver first requires `V = n²` for an odd `n >= 3`. It identifies the four degree-two corner candidates and runs breadth-first search from one corner. A valid square has the other corner distances `n - 1`, `n - 1`, and `2(n - 1)`. It chooses either adjacent corner and runs a second breadth-first search.

Let `d0(v)` be a node's distance from the origin corner, and `d1(v)` its distance from the chosen adjacent corner. Orient those corners as `(0, 0)` and `(0, n - 1)`. A genuine grid node `(r, c)` satisfies:

```text
d0 = r + c
d1 = r + (n - 1 - c)
```

Therefore the coordinates are forced:

```text
r = (d0 + d1 - (n - 1)) / 2
c = (d0 - d1 + (n - 1)) / 2
```

The solver requires every result to be integral and in bounds, every coordinate to be occupied exactly once, and the occupied coordinates to equal the complete `n` by `n` square. Finally, for every node, its actual neighbour set must exactly equal the labels at its in-bounds orthogonally adjacent coordinates.

This is stronger than checking node counts or degree counts: missing, extra, or rewired edges fail the final exact-neighbour comparison.

Part 2 reuses these validated coordinates. It enumerates the eight square-lattice orientations (the four quarter-turn rotations, with and without a flip), translates each candidate so light `1` reaches its anchor, and retains candidates on which lights `2` and `3` also reach their anchors. Exactly one orientation must agree. The solver then applies that orientation and translation to the target. Only axis swaps, sign flips, and integer translation are supported; arbitrary-angle rotation and scaling are outside the puzzle contract. All calculations use integers.

## Correctness argument

In an orthogonal grid, shortest-path distance is Manhattan distance. Distances from two adjacent corners consequently satisfy the two equations above, whose sum and difference uniquely determine each node's row and column. The coverage and uniqueness checks establish a bijection between graph nodes and all square coordinates. The final neighbour-set check establishes that this bijection preserves every edge in both directions and permits no additional edge. Thus an accepted graph is isomorphic to the required full square grid, and the label returned at `(n // 2, n // 2)` is exactly its unique centre.

For Part 2, every supported placement is one of the eight enumerated symmetries followed by a translation. Anchoring the translation at light `1` leaves only the orientation to choose; agreement by lights `2` and `3`, together with the exactly-one-candidate check, proves the selected placement is uniquely forced. Applying that same bijection to the target therefore yields its required anchored coordinate.

## Complexity

Parsing, the two breadth-first searches, coordinate construction, and exact edge validation each take `O(V + E)` time. The graph, distance maps, coordinate maps, and queues use `O(V + E)` space. For a square grid, `E = O(V)`, so both bounds are linear in the input graph size.

Part 2 tests a constant eight orientations after the shared validation, so it retains `O(V + E)` time and space complexity.

## Error policy

Parsing rejects empty input, malformed declarations, non-positive IDs, self-loops, interior blank lines, and whitespace inside numeric syntax. Surrounding whitespace on declaration lines, CRLF input, a final newline, duplicate wire mentions, and reverse mentions are accepted.

Solving raises `ValueError` for disconnected graphs, non-square or even node counts, and any topology that is not exactly a full odd square grid. The CLI reports malformed content, invalid topology, unreadable files, invalid text encoding, and excess arguments as a concise diagnostic on standard error and returns nonzero without a traceback.

Part 2 additionally rejects malformed or missing anchors, absent anchor or target labels, inconsistent anchor positions, and ambiguous layouts for which the anchors admit zero or multiple orientations. Collinear anchors, for example, can leave a reflection unresolved and are rejected rather than guessed.

## Verification

The implementation was prepared against the committed public contract tests for both parts. Per the task's execution policy, native host execution is prohibited; CPython CI and the private-input Pyodide WASM run remain pending and must be performed by Friday.
