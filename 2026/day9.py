"""Advent of Code 2026, Day 9: repair damaged trace shapes."""

from collections import deque
from pathlib import Path
import sys


SHAPE_EDGES = {
    "|": frozenset(("U", "D")),
    "-": frozenset(("L", "R")),
    "F": frozenset(("D", "R")),
    "7": frozenset(("D", "L")),
    "L": frozenset(("U", "R")),
    "J": frozenset(("U", "L")),
}
SHAPE_COSTS = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}
STEPS = {
    "U": (-1, 0, "D"),
    "D": (1, 0, "U"),
    "L": (0, -1, "R"),
    "R": (0, 1, "L"),
}
VALID_SYMBOLS = frozenset("#.|-F7LJ")
ALL_SHAPES = frozenset(SHAPE_EDGES)
EDGE_TO_SHAPE = {edges: shape for shape, edges in SHAPE_EDGES.items()}


def _parse(text):
    """Validate and return the input as a rectangular list of rows."""
    if not isinstance(text, str):
        raise ValueError("grid input must be text")

    normalized = text.replace("\r\n", "\n")
    if "\r" in normalized:
        raise ValueError("bare carriage returns are not permitted")
    if normalized.endswith("\n"):
        normalized = normalized[:-1]

    rows = normalized.split("\n")
    if not normalized or any(not row for row in rows):
        raise ValueError("grid must contain nonempty rows")
    width = len(rows[0])
    if any(len(row) != width for row in rows):
        raise ValueError("grid must be rectangular")
    if any(character not in VALID_SYMBOLS for row in rows for character in row):
        raise ValueError("grid contains an invalid symbol")
    return rows


def _domains(text):
    """Apply reciprocal arc consistency and return rows and shape domains."""
    rows = _parse(text)
    height = len(rows)
    width = len(rows[0])
    domains = []
    work = deque()
    queued = set()

    for row_index, row in enumerate(rows):
        domain_row = []
        for column, character in enumerate(row):
            if character == "#":
                domain_row.append(None)
            elif character == ".":
                domain_row.append(ALL_SHAPES)
                work.append((row_index, column))
                queued.add((row_index, column))
            else:
                domain_row.append(frozenset((character,)))
                work.append((row_index, column))
                queued.add((row_index, column))
        domains.append(domain_row)

    while work:
        row, column = work.popleft()
        queued.remove((row, column))
        domain = domains[row][column]
        kept = set()

        for shape in domain:
            edges = SHAPE_EDGES[shape]
            for direction, (dr, dc, opposite) in STEPS.items():
                other_row = row + dr
                other_column = column + dc
                if not (0 <= other_row < height and 0 <= other_column < width):
                    if direction in edges:
                        break
                    continue

                neighbor = domains[other_row][other_column]
                if neighbor is None:
                    if direction in edges:
                        break
                    continue

                wants_edge = direction in edges
                if not any(
                    (opposite in SHAPE_EDGES[other]) == wants_edge
                    for other in neighbor
                ):
                    break
            else:
                kept.add(shape)

        revised = frozenset(kept)
        if not revised:
            raise ValueError("inconsistent board")
        if revised == domain:
            continue

        domains[row][column] = revised
        for dr, dc, _ in STEPS.values():
            other = (row + dr, column + dc)
            other_row, other_column = other
            if (
                0 <= other_row < height
                and 0 <= other_column < width
                and domains[other_row][other_column] is not None
                and other not in queued
            ):
                work.append(other)
                queued.add(other)

    return rows, domains


def repair(text):
    """Return the locally forced repairs, leaving ambiguous cells as dots."""
    rows, domains = _domains(text)
    repaired = []
    for row_index, row in enumerate(rows):
        output_row = []
        for column, character in enumerate(row):
            domain = domains[row_index][column]
            if character == "#":
                output_row.append("#")
            elif len(domain) == 1:
                output_row.append(next(iter(domain)))
            else:
                output_row.append(".")
        repaired.append("".join(output_row))
    return "\n".join(repaired)


def solve(text):
    """Return the Part 1 score for existing and uniquely deduced traces."""
    rows, domains = _domains(text)
    total = 0
    for row, line in enumerate(rows):
        for column, character in enumerate(line):
            domain = domains[row][column]
            if character != "#" and len(domain) == 1:
                shape = next(iter(domain))
                total += SHAPE_COSTS[shape] * (1 + row + 1000 * column)
    return total


def _part2_problem(text):
    """Return a trace graph and its initial edge constraints for Part 2."""
    rows = _parse(text)
    height = len(rows)
    width = len(rows[0])
    vertices = {}
    positions = []
    for row in range(height):
        for column in range(width):
            if rows[row][column] != "#":
                vertices[(row, column)] = len(positions)
                positions.append((row, column))
    if not positions:
        raise ValueError("Part 2 requires at least one trace tile")

    edges = []
    incident = [[] for _ in positions]
    directed_edge = {}
    for (row, column), vertex in vertices.items():
        for direction in ("D", "R"):
            dr, dc, opposite = STEPS[direction]
            neighbor_position = (row + dr, column + dc)
            neighbor = vertices.get(neighbor_position)
            if neighbor is None:
                continue
            edge = len(edges)
            edges.append((vertex, neighbor))
            incident[vertex].append(edge)
            incident[neighbor].append(edge)
            directed_edge[(vertex, direction)] = edge
            directed_edge[(neighbor, opposite)] = edge

    # -1 is undecided, 0 is absent, and 1 is present.
    state = [-1] * len(edges)

    def constrain(edge, value):
        current = state[edge]
        if current != -1 and current != value:
            raise ValueError("inconsistent fixed trace shapes")
        state[edge] = value

    for position, vertex in vertices.items():
        symbol = rows[position[0]][position[1]]
        if symbol == ".":
            continue
        wanted = SHAPE_EDGES[symbol]
        for direction in STEPS:
            edge = directed_edge.get((vertex, direction))
            if direction in wanted:
                if edge is None:
                    raise ValueError("fixed trace edge leaves the board")
                constrain(edge, 1)
            elif edge is not None:
                constrain(edge, 0)
    return rows, positions, edges, incident, state


def _propagate_part2(state, edges, incident):
    """Propagate degree and no-premature-cycle constraints in place."""
    vertex_count = len(incident)
    while True:
        changed = False

        for edge_ids in incident:
            present = sum(state[edge] == 1 for edge in edge_ids)
            unknown = [edge for edge in edge_ids if state[edge] == -1]
            if present > 2 or present + len(unknown) < 2:
                raise ValueError("trace tiles cannot all have degree two")
            if present == 2:
                for edge in unknown:
                    state[edge] = 0
                    changed = True
            elif present + len(unknown) == 2:
                for edge in unknown:
                    state[edge] = 1
                    changed = True

        parent = list(range(vertex_count))
        size = [1] * vertex_count

        def find(vertex):
            while parent[vertex] != vertex:
                parent[vertex] = parent[parent[vertex]]
                vertex = parent[vertex]
            return vertex

        def union(first, second):
            first = find(first)
            second = find(second)
            if first == second:
                return False
            if size[first] < size[second]:
                first, second = second, first
            parent[second] = first
            size[first] += size[second]
            return True

        closed_cycle = False
        for edge, (first, second) in enumerate(edges):
            if state[edge] != 1:
                continue
            if not union(first, second):
                root = find(first)
                if size[root] != vertex_count:
                    raise ValueError("forced trace closes a proper subcycle")
                closed_cycle = True

        if closed_cycle:
            if any(sum(state[edge] == 1 for edge in edge_ids) != 2 for edge_ids in incident):
                raise ValueError("full trace cycle has invalid degrees")
            for edge, value in enumerate(state):
                if value == -1:
                    state[edge] = 0
                    changed = True
        else:
            for edge, (first, second) in enumerate(edges):
                root = find(first)
                if (
                    state[edge] == -1
                    and root == find(second)
                    and size[root] != vertex_count
                ):
                    state[edge] = 0
                    changed = True

        # Even undecided edges must still be capable of connecting every tile.
        start = 0
        seen = {start}
        pending = [start]
        while pending:
            vertex = pending.pop()
            for edge in incident[vertex]:
                if state[edge] == 0:
                    continue
                first, second = edges[edge]
                neighbor = second if first == vertex else first
                if neighbor not in seen:
                    seen.add(neighbor)
                    pending.append(neighbor)
        if len(seen) != vertex_count:
            raise ValueError("trace tiles cannot form one loop")

        if not changed:
            return


def _part2_solutions(text, limit=2):
    """Find at most ``limit`` distinct globally valid Part 2 repairs."""
    rows, positions, edges, incident, initial = _part2_problem(text)
    solutions = []
    stack = [initial]
    while stack and len(solutions) < limit:
        state = stack.pop()
        try:
            _propagate_part2(state, edges, incident)
        except ValueError:
            continue

        undecided = [edge for edge, value in enumerate(state) if value == -1]
        if undecided:
            # Prefer an edge at the most constrained unfinished vertex.
            choices = []
            for vertex, edge_ids in enumerate(incident):
                unknown = [edge for edge in edge_ids if state[edge] == -1]
                if unknown:
                    choices.append((len(unknown), vertex, unknown[0]))
            edge = min(choices)[2]
            absent = state.copy()
            absent[edge] = 0
            present = state.copy()
            present[edge] = 1
            stack.append(absent)
            stack.append(present)
            continue

        repaired = [list(row) for row in rows]
        valid = True
        for vertex, (row, column) in enumerate(positions):
            directions = set()
            for direction in STEPS:
                dr, dc, _ = STEPS[direction]
                neighbor_position = (row + dr, column + dc)
                for edge in incident[vertex]:
                    first, second = edges[edge]
                    neighbor = second if first == vertex else first
                    if positions[neighbor] == neighbor_position and state[edge] == 1:
                        directions.add(direction)
                        break
            shape = EDGE_TO_SHAPE.get(frozenset(directions))
            if shape is None:
                valid = False
                break
            repaired[row][column] = shape
        if valid:
            solutions.append("\n".join("".join(row) for row in repaired))
    return solutions


def repair_part2(text):
    """Return the unique repair in which every trace tile forms one loop."""
    solutions = _part2_solutions(text)
    if not solutions:
        raise ValueError("board has no single-loop repair")
    if len(solutions) != 1:
        raise ValueError("board has multiple single-loop repairs")
    return solutions[0]


def solve_part2(text):
    """Return the score of the unique full-board single-loop repair."""
    repaired = repair_part2(text)
    return sum(
        SHAPE_COSTS[shape] * (1 + row + 1000 * column)
        for row, line in enumerate(repaired.split("\n"))
        for column, shape in enumerate(line)
        if shape != "#"
    )


def main(argv=None):
    """Read an input file, print the selected answer, and return a status code."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    part = "1"
    paths = []
    index = 0
    while index < len(arguments):
        argument = arguments[index]
        if argument == "--part":
            if index + 1 >= len(arguments) or part != "1":
                print("Error: usage: day9.py [--part {1,2}] [input_path]", file=sys.stderr)
                return 2
            part = arguments[index + 1]
            index += 2
        elif argument.startswith("--part="):
            if part != "1":
                print("Error: usage: day9.py [--part {1,2}] [input_path]", file=sys.stderr)
                return 2
            part = argument.partition("=")[2]
            index += 1
        else:
            paths.append(argument)
            index += 1
    if part not in ("1", "2") or len(paths) > 1:
        print("Error: usage: day9.py [--part {1,2}] [input_path]", file=sys.stderr)
        return 2

    input_path = (
        Path(paths[0])
        if paths
        else Path(__file__).resolve().parent / "resources" / "day9_input.txt"
    )
    try:
        text = input_path.read_text(encoding="utf-8")
        answer = solve(text) if part == "1" else solve_part2(text)
    except (OSError, UnicodeError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(f"Part {part}: {answer}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
