# 2026 Day 10: Icy Expanse

## Part 1

Each region is a rectangular grid. A robot (`@`) can move one orthogonal tile per instruction through paths (`.`) and shelters (`S`), but not crystals (`#`). One robot moves at a time, two robots cannot share a tile, and the goal is to put every robot on a distinct shelter. The answer is the product of the minimum instruction counts for all regions.

For the three public example regions, the minima are 28, 36, and 48, so the public combined answer is:

```text
28 * 36 * 48 = 48384
```

## Algorithm

The solver models a region as a minimum-cost flow network:

- Every non-wall grid tile is a vertex.
- Each orthogonal grid adjacency has capacity equal to the robot count and unit cost in both directions.
- A source connects to each robot start with capacity one and zero cost.
- Every shelter connects to a sink with capacity one and zero cost.

One unit of flow is sent per robot. Successive shortest augmenting paths are found in the residual graph with SPFA, which supports the negative-cost reverse arcs introduced by earlier augmentations. If fewer than all robot units can reach the sink, the region is infeasible. Shelter capacity one enforces distinct destinations, while flow optimization chooses assignments globally rather than greedily sending each robot to its nearest shelter.

### Why tile occupancy does not change the optimum

Any legal move sequence traces an integral transport flow from robot starts to occupied shelters, and every move contributes one to its cost. The minimum flow cost is therefore a lower bound.

Conversely, an integral optimum can have any directed flow cycle removed; grid moves have positive cost, so removing such a cycle only improves the solution. The remaining flow decomposes into source-to-shelter paths without directed cycles. Shelters begin vacant. Along this acyclic flow, a vacancy can be propagated backward from a destination: move the nearest preceding robot forward along a flow edge, which vacates its old tile, and repeat. Empty transit tiles are simply crossed by moving the next required robot forward. Processing sinkward flow before its predecessors schedules all flow units as single-robot moves, never places two robots on one tile, and uses exactly one move per unit of edge flow. Thus the flow lower bound is attainable even though robots are indistinguishable and move sequentially.

Shelters remain traversable, extra shelters are supported, and disconnected regions are accepted exactly when every robot can be routed to a distinct reachable shelter.

## Complexity

Let `W` be the number of walkable tiles, `A` the number of orthogonal walkable adjacencies, `R` the number of robots, and `S` the number of shelters. The residual network has `V = W + 2` vertices and `E = O(A + R + S)` residual/forward arcs up to constant factors.

SPFA has a worst-case `O(VE)` bound for one residual shortest-path search. There are `R` augmentations, so the worst-case running time is `O(RVE)`, or `O(R(W + 2)(A + R + S))`. Space usage is `O(V + E)`.

## Usage

Run with an explicit input path:

```text
python 2026/day10.py path/to/input.txt
```

With no argument, the script reads `resources/day10_input.txt` relative to `day10.py`, not relative to the current working directory. Successful output has this form:

```text
Part 1: 48384
```

Missing files, malformed regions, insufficient or unreachable shelters, and unsupported arguments produce a friendly command-line error without a traceback.

## Tests

The standard-library test suite can be run with:

```text
python -m unittest discover -s 2026/tests -p test_day10.py -v
```

The tests cover the public examples, exact movement against a small independent configuration-state BFS oracle, global assignment choices, narrow passages, cycles, extra and disconnected shelters, larger robot counts, input validation, arbitrary-precision products, and CLI behavior.

Part 2 has not been specified and is intentionally not implemented.
