Advent of Code 2026 Day 8: Word Pass

Part 1

The solver parses the three labelled fields, then stores the growing word as a
list of characters. For step N it first verifies that all N source characters
already exist, copies the slice beginning at position N, reverses that snapshot,
and appends it. Growth stops as soon as the requested one-based window exists;
a zero-length password returns immediately without growing the seed.

For a final generated length n, the algorithm uses O(n) time and O(n) space.

Part 2

Part 2 adds 100000000000000 to the requested start, so constructing the word is
not practical. After N complete steps the word length is

    S + N(N + 1) / 2

where S is the seed length. For any requested one-based position, integer square
root inversion of this triangular length finds the append step containing it;
small exact-integer adjustments on either side make the boundary choice exact.
If the position is offset J within step N's appended block, reversal means its
source position is 2N - J. Repeating that mapping strictly descends through the
character's ancestry until its position lies in the seed. This proves that the
returned character is the same one direct expansion would produce, without
storing the expanded word.

Each ancestry mapping reduces a position to O(sqrt(position)), so a character
uses O(log log(position)) ancestry steps and O(1) stored integers. A password of
length L therefore uses O(L log log P) ancestry steps and O(L) output space,
where P is its largest position. These counts treat arithmetic operations as
unit cost; Python big-integer multiplication and integer square root have costs
that grow with the number of bits in P.

Run the solver with the default input at 2026/resources/day8_input.txt:

    python 2026/day8.py

Or provide an input path explicitly:

    python 2026/day8.py path/to/input.txt

Part 1 is the default. Select Part 2 with either the default or an explicit
input path:

    python 2026/day8.py --part 2
    python 2026/day8.py --part 2 path/to/input.txt

Run the public contract tests with:

    python -m unittest discover -s 2026/tests -p test_day8.py -v
