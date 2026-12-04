# Day 4

For each barcode, find the shortest nonempty instruction sequence whose repeated colors can produce every fixed color. A `?` may be any color. The instruction length does not have to divide the barcode length.

Part 1 treats every nonempty input row as a separate barcode and sums their shortest instruction lengths. Part 2 removes all LF or CRLF document newlines, including blank lines, and treats the remaining characters as one giant barcode. Consequently, its repeating period continues across the original row boundaries rather than being a sum of row results.

## Input and API

A barcode contains only lowercase `r`, `o`, `y`, `g`, `b`, `v`, and `?` characters.

- `minimum_instructions(barcode)` returns the shortest compatible instruction length and rejects empty or invalid barcodes.
- `solve(text)` sums that value over all rows. Empty whole input returns zero. LF and CRLF rows and one trailing newline are accepted; blank rows, bare carriage returns, whitespace, and invalid characters are rejected.
- `solve_part2(text)` removes LF and CRLF newlines and returns the shortest instruction length for the combined barcode. Empty or newline-only input returns zero. Blank lines are ignored, while bare carriage returns, non-newline whitespace, and invalid characters are rejected.
- `main(argv)` accepts `--part {1,2}` followed by an optional input path. The part defaults to 1, preserving the original invocation. The input defaults to `resources/day4_input.txt` beside the script, and the command prints `Part 1: <answer>` or `Part 2: <answer>` for the selected part.

The six Part 1 public examples have a total of 16. The Part 2 screenshot's rows form one barcode whose answer is also 16.

## Algorithm

Try candidate periods `p` in increasing order from 1 through the barcode length. Positions with the same `index mod p` must be emitted by the same instruction. For each fixed-color position, record the color required by its residue class. Reject `p` if another fixed position in that class requires a different color. Wildcards impose no requirement. The first period without a conflict is the answer.

This residue-consistency check is necessary: a repeated instruction assigns one color to each residue, so conflicting fixed colors in one class cannot both be produced. It is also sufficient: assign each constrained residue its recorded color and assign any unconstrained residue an arbitrary valid color. Repeating those instructions matches every fixed position, while each wildcard can take the emitted color. Since periods are examined in increasing order, the first compatible one is the shortest.

Part 1 applies this algorithm independently to each row and adds the results. Part 2 first normalizes CRLF newlines, rejects any remaining bare carriage return, removes every LF, and applies the same algorithm once to the combined barcode. Removing only document newlines preserves the exact barcode character order and ensures periods cross every former row boundary. If no characters remain, Part 2 returns zero without requesting a nonempty instruction sequence.

For barcode length `n`, checking one period takes `O(n)` time. Trying all periods takes `O(n^2)` time in the worst case and uses `O(n)` auxiliary space. For Part 1, the worst-case running time is `O(sum(n_i^2))` for row lengths `n_i`, with `O(max(n_i))` auxiliary space. For Part 2, if `N` is the combined barcode length, normalization takes `O(N)` time and space, then period search takes `O(N^2)` time and `O(N)` auxiliary space; the overall bounds are `O(N^2)` time and `O(N)` space.
