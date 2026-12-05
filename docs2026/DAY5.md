# Day 5: Rhythmic Factory

## Part one

The display starts at `0`. Each bracketed button transforms the current nonnegative integer by appending digits, multiplying, floor-dividing, replacing decimal digit sequences, converting to octal digits, or deleting the last decimal digit. Part one asks for the sum of all distinct values reachable with at most three button presses, including the initial value reached with no presses.

The solver performs breadth-first exploration from `0`. It stores every value already reached and expands only the newly discovered frontier. This is sound because future transitions depend only on the current numeric value: if the same value is found again later, its earlier discovery has at least as many presses remaining and therefore covers every continuation available to the later path. No numeric upper bound is used.

For the public sample

```text
[9] [*9] [/2] [1->9] [oct] [bksp]
```

the sum is `4268`.

## Correctness

At depth zero, the reached set is `{0}`, exactly the value reachable with no presses. Assume that after a depth the reached set contains exactly all values reachable in at most that many presses, and the frontier contains the values first reachable at that depth. Applying every button to every frontier value generates every state first reachable at the next depth. Removing previously reached values cannot remove a necessary continuation, because an identical numeric state has identical future transitions and its earlier occurrence leaves at least as many presses available. Adding the remaining generated values therefore establishes the invariant for the next depth. After three iterations, the reached set is exactly the distinct values reachable with at most three presses, so summing it produces the required answer.

## Complexity

Let `U` be the number of unique reachable states through the requested depth, `B` the number of buttons, and `C` the maximum cost of one button operation on the digits of a reached value. Each unique state that can be expanded is processed once against every button, giving `O(U * B * C)` time. The reached set and frontier store at most `U` integer states, requiring `O(U)` states of space (or `O(U * L)` digits when accounting for integer representation size, where `L` is the maximum stored digit length).

## Usage

```console
python 2026/day5.py [input_path]
```

Without an explicit path, the script reads `resources/day5_input.txt` relative to the script directory.
