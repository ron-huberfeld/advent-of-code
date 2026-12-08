Advent of Code 2026 Day 8: Word Pass

Part 1

The solver parses the three labelled fields, then stores the growing word as a
list of characters. For step N it first verifies that all N source characters
already exist, copies the slice beginning at position N, reverses that snapshot,
and appends it. Growth stops as soon as the requested one-based window exists;
a zero-length password returns immediately without growing the seed.

For a final generated length n, the algorithm uses O(n) time and O(n) space.

Run the solver with the default input at 2026/resources/day8_input.txt:

    python 2026/day8.py

Or provide an input path explicitly:

    python 2026/day8.py path/to/input.txt

Run the public contract tests with:

    python -m unittest discover -s 2026/tests -p test_day8.py -v
