# Advent of Code 2026

## Day 1

`day1.py` solves both parts using only the Python standard library. Part 1 multiplies the three distinct most-frequent container IDs; Part 2 multiplies the three distinct least-frequent IDs.

Run it with a local input file from any working directory:

```bash
python /path/to/advent-of-code/2026/day1.py /path/to/input.txt
```

Part 1 is the default. Select Part 2 with `--part 2`:

```bash
python /path/to/advent-of-code/2026/day1.py --part 2 /path/to/input.txt
```

If the path is omitted, the script looks for `resources/day1_input.txt` relative to `day1.py`. Personal puzzle input is intentionally not committed.

Run the tests with:

```bash
python -m unittest discover -s 2026/tests -v
```
