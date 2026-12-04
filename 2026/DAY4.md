# Day 4: Part 1

For each nonempty barcode, find the shortest instruction sequence whose repeated colors can produce every fixed color in the barcode. A `?` may be any color. The instruction length does not have to divide the barcode length.

## Input and API

A barcode contains only lowercase `r`, `o`, `y`, `g`, `b`, `v`, and `?` characters.

- `minimum_instructions(barcode)` returns the shortest compatible instruction length and rejects empty or invalid barcodes.
- `solve(text)` sums that value over all rows. Empty whole input returns zero. LF and CRLF rows and one trailing newline are accepted; blank rows, bare carriage returns, whitespace, and invalid characters are rejected.
- `main(argv)` accepts an optional input path, defaults to `resources/day4_input.txt` beside the script, and prints `Part 1: <answer>`.

The six public examples have a total of 16.

## Algorithm

Try candidate periods `p` in increasing order from 1 through the barcode length. Positions with the same `index mod p` must be emitted by the same instruction. For each fixed-color position, record the color required by its residue class. Reject `p` if another fixed position in that class requires a different color. Wildcards impose no requirement. The first period without a conflict is the answer.

This residue-consistency check is necessary: a repeated instruction assigns one color to each residue, so conflicting fixed colors in one class cannot both be produced. It is also sufficient: assign each constrained residue its recorded color and assign any unconstrained residue an arbitrary valid color. Repeating those instructions matches every fixed position, while each wildcard can take the emitted color. Since periods are examined in increasing order, the first compatible one is the shortest.

For barcode length `n`, checking one period takes `O(n)` time. Trying all periods takes `O(n^2)` time in the worst case and uses `O(n)` auxiliary space. Across the input, the worst-case running time is `O(sum(n_i^2))` for row lengths `n_i`.
