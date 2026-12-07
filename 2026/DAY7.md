Advent of Code 2026 — Day 7: Lava Flows

Part 1 resolves the exact coordinate of `SHOVEL` from absolute, offset, and midpoint location declarations.

## Public sample

```text
A is at 10606,13707
B is +17,-161 from A
C is -91,+60 from D
E is at 10379,13888
G is +0,-0 from H
SHOVEL is between F and C
F is at 9960,13817
D is between E and B
```

The result is `(10185, 13797)`.

## Usage

Run with the default input at `2026/resources/day7_input.txt`:

```console
python 2026/day7.py
```

Or provide an explicit path (which also works from a different current directory):

```console
python /path/to/2026/day7.py /path/to/input.txt
```

Successful output has this form:

```text
Part 1: 10185,13797
```

The import-safe Python API is:

```python
from fractions import Fraction

coordinate: tuple[Fraction, Fraction] = solve(text)
```

Both values are always `Fraction` instances. Integers print naturally (for example, `4`), while non-integral results retain their exact representation (for example, `1/2`).

## Algorithm

The parser first validates every non-blank declaration, retaining repeated names as alternative definitions. Resolution then uses an iterative dependency worklist. Absolute declarations seed the queue; resolving a location updates only definitions that depend on it. A definition becomes ready once all of its distinct dependencies are known. The first ready alternative resolves its location, while unrelated cycles and missing references remain unresolved without blocking `SHOVEL`.

Graph construction and worklist processing take `O(V + E)` operations and use `O(V + E)` space, where `V` is the number of declarations and `E` is the number of dependency edges. Exact integer and fraction arithmetic also has operand-size-dependent bit complexity.

## Scope and errors

The Part 1 input guarantees that `SHOVEL` is forward-solvable. The solver does not infer a referenced parent backward from a child and is not a general equation solver. Midpoints use exact rational arithmetic and are never rounded.

Invalid syntax, blank interior lines, empty input, a missing `SHOVEL` declaration, and an unresolvable `SHOVEL` raise `ValueError` from `solve`. The command-line interface reports input and validation failures on standard error, exits nonzero, and does not display a traceback.

No private puzzle input is included in this documentation or used by the public implementation examples.
