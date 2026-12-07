Advent of Code 2026 — Day 7: Lava Flows

Part 1 resolves the exact coordinate of `SHOVEL` from absolute, offset, and midpoint location declarations. Part 2 finds `X` by treating every declaration as a simultaneous linear constraint, including repeated declarations for the same name.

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

Select Part 2 with `--part 2`; the option can appear before or after the input path:

```console
python 2026/day7.py --part 2 /path/to/input.txt
python 2026/day7.py /path/to/input.txt --part 2
```

`--part 1` is the default, so existing Part 1 commands remain unchanged. Both parts use the same script-relative default input when no path is supplied.

Successful output has this form:

```text
Part 1: 10185,13797
```

The import-safe Python API is:

```python
from fractions import Fraction

coordinate: tuple[Fraction, Fraction] = solve(text)
x_coordinate: tuple[Fraction, Fraction] = solve_part2(text)
```

Both values are always `Fraction` instances. Integers print naturally (for example, `4`), while non-integral results retain their exact representation (for example, `1/2`).

## Part 2 synthetic example

The public Part 1 sample does not contain `X`, so it is not a Part 2 sample. For example, these synthetic constraints determine `X` by working backward through a midpoint:

```text
MID is at 10,10
A is at 2,6
MID is between A and X
```

The Part 2 result is `(18, 14)`.

## Algorithms

### Part 1

The parser first validates every non-blank declaration, retaining repeated names as alternative definitions. Resolution then uses an iterative dependency worklist. Absolute declarations seed the queue; resolving a location updates only definitions that depend on it. A definition becomes ready once all of its distinct dependencies are known. The first ready alternative resolves its location, while unrelated cycles and missing references remain unresolved without blocking `SHOVEL`.

Graph construction and worklist processing take `O(V + E)` operations and use `O(V + E)` space, where `V` is the number of declarations and `E` is the number of dependency edges. Exact integer and fraction arithmetic also has operand-size-dependent bit complexity.

### Part 2

Each declaration becomes a sparse linear equation for both coordinate axes. The solver performs deterministic sparse Gaussian elimination with exact `Fraction` arithmetic and lexical pivot selection. It rejects a contradiction anywhere in the system. It then reduces the expression for `X` against the echelon basis: `X` is unique exactly when that expression reduces completely, even if unrelated variables remain free. Free variables are never assigned arbitrary values.

For `V` location variables and `E` equations, Gaussian elimination has `O(min(V, E) * V * E)` arithmetic operations in the dense worst case (cubic for a square system), with `O(V * E)` worst-case coefficient storage. Sparse inputs may use substantially less work and space, but elimination can introduce fill. Exact rational arithmetic additionally has operand-size-dependent bit complexity.

## Scope and errors

The Part 1 input guarantees that `SHOVEL` is forward-solvable. The Part 1 solver does not infer a referenced parent backward from a child and treats repeated declarations as alternative forward routes. Part 2 instead requires all declarations to hold and can solve constraints backward or through coupled cycles. Midpoints use exact rational arithmetic and are never rounded.

Invalid syntax, blank interior lines, empty input, a missing `SHOVEL` declaration, and an unresolvable `SHOVEL` raise `ValueError` from `solve`. The command-line interface reports input and validation failures on standard error, exits nonzero, and does not display a traceback.

`solve_part2` raises `ValueError` when `X` is absent, its coordinate remains ambiguous, or any declarations are inconsistent. Other locations may remain underdetermined as long as `X` itself is unique. The CLI accepts only `--part 1` and `--part 2`; invalid choices and missing files produce usage or error messages on standard error and a nonzero exit status.

No private puzzle input is included in this documentation or used by the public implementation examples.
