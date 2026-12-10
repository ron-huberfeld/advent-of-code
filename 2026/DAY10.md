# 2026 Day 10: Icy Expanse

## Part 1

Each region is a rectangular grid. A robot (`@`) can move one orthogonal tile per instruction through paths (`.`) and shelters (`S`), but not crystals (`#`). One robot moves at a time, two robots cannot share a tile, and the goal is to put every robot on a distinct shelter. The answer is the product of the minimum instruction counts for all regions.

For the three public example regions, the minima are 28, 36, and 48, so the public combined answer is:

```text
28 * 36 * 48 = 48384
```

## Part 1 algorithm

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

## Part 1 complexity

Let `W` be the number of walkable tiles, `A` the number of orthogonal walkable adjacencies, `R` the number of robots, and `S` the number of shelters. The residual network has `V = W + 2` vertices and `E = O(A + R + S)` residual/forward arcs up to constant factors.

SPFA has a worst-case `O(VE)` bound for one residual shortest-path search. There are `R` augmentations, so the worst-case running time is `O(RVE)`, or `O(R(W + 2)(A + R + S))`. Space usage is `O(V + E)`.

## Part 2

Part 2 broadcasts one direction (`U`, `D`, `L`, or `R`) to every robot in a region at once. A robot blocked by a wall, the grid boundary, or a robot that cannot vacate its tile stays put. Movement is simultaneous, so a chain of adjacent robots can move when its leading robot vacates. Shelters are ordinary walkable tiles: a robot on one still follows later broadcasts. The goal is for all robots to occupy distinct shelters at the same instant.

The public region minima are 21, 16, and 34, giving `21 * 16 * 34 = 11424`.

### Part 2 algorithm and correctness

Walkable connected components are converted to deterministic four-transition automata. Components without robots are irrelevant. A search state records the sorted occupied cells in every remaining component; sorting makes robots indistinguishable. For a broadcast, the solver first marks robots whose next tile is walkable, then repeatedly removes any robot whose destination is occupied by a robot that will not move. This fixed point is exactly simultaneous movement: vacancy chains move from their leading end, while a chain ending at an obstruction remains stationary. Therefore every generated edge is one legal broadcast, and every possible broadcast is generated.

The solver runs A* over these finite joint occupancy states. Its basic heuristic is the maximum, over robots, of the ordinary shortest distance to any shelter when other robots are ignored. One broadcast moves a robot by at most one tile, so this is an admissible and consistent lower bound. For pairs of one-robot components, reverse BFS over the product of their deterministic automata precomputes the exact number of shared broadcasts needed for both robots. The maximum of these pair distances and the basic bound remains admissible and consistent; they must be combined with `max`, never summed, because a single broadcast is shared. A missing pair path proves that the complete problem is unreachable. Large pair products are safely skipped in favor of the weaker basic bound rather than rejecting valid input.

A* reopens a state if a shorter route is found and discards stale queue entries. Since the state space is finite and every edge has unit cost, it returns an optimal goal distance or exhausts all reachable states and raises `ValueError`. This also handles multiple colliding robots in one connected component, extra shelters, and robots that must leave shelters temporarily.

### Part 2 complexity

Joint occupancy search is exponential in the number of robots in the worst case: a component with `W` cells and `R` indistinguishable robots can have up to `C(W, R)` occupancy states, and independent components multiply their state counts. Each expanded state considers four broadcasts. A pair pattern for component sizes `W1` and `W2` costs `O(W1 * W2)` time and space; patterns above the implementation's memory threshold are omitted without affecting exactness. Thus the heuristic improves practical search but does not make a false polynomial-time guarantee.

## Usage

Run with an explicit input path:

```text
python 2026/day10.py path/to/input.txt
```

With no argument, the script reads `resources/day10_input.txt` relative to `day10.py`, not relative to the current working directory. Successful output has this form:

```text
Part 1: 48384
```

Part 1 remains the default. Select Part 2 explicitly:

```text
python 2026/day10.py --part 2 path/to/input.txt
Part 2: 11424
```

Missing files, malformed regions, insufficient or unreachable shelters, and unsupported arguments produce a friendly command-line error without a traceback.

## Tests

The standard-library test suite can be run with:

```text
python -m unittest discover -s 2026/tests -p test_day10.py -v
```

The tests cover both parts' public examples, exact movement against independent finite-state BFS oracles, simultaneous vacancy chains and blocking, global assignment choices, narrow passages, cycles, extra and disconnected shelters, larger robot counts, unreachable states, input validation, arbitrary-precision products, and CLI behavior.
