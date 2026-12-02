# 2026 Day 2

The sleigh follows the repeating waypoint cycle `roygbv`, starts at red, and only moves forward. Selecting the current color requires a complete six-waypoint cycle.

Part 1 executes instructions in their input order. For example, `obbvb` travels 16 waypoints and `roygbv` travels 11.

Part 2 may reorder the remaining instructions. After every instruction it greedily chooses the available color furthest forward: the current color (six steps) is preferred first, then its predecessor (five steps), and so on. The choice is recomputed after every move; it does not search for a globally optimal permutation. For example, `rybryb` is executed as `rrbbyy` and travels 32 waypoints, while `vrvbvg` is executed as `rvvvbg` and travels 33.

Run Part 1 (the default) with a specific input file:

    python 2026/day2.py path/to/input.txt

Run Part 2 with:

    python 2026/day2.py --part 2 path/to/input.txt

Without an input path, the CLI reads `2026/resources/day2_input.txt`. It prints `Part 1: <result>` or `Part 2: <result>` for the selected part.

Input may have surrounding whitespace. Internal whitespace, uppercase letters, and characters outside `roygbv` are rejected. An empty input has result `0`.

Run the Day 2 tests with:

    python -m unittest 2026/tests/test_day2.py
