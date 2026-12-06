"""Advent of Code 2026, Day 6, Part 1."""

from __future__ import annotations

import math
import re
import sys
from collections import deque
from pathlib import Path


_CONNECTION_LINE = re.compile(r"[1-9][0-9]*-(?:[1-9][0-9]*)(?:,[1-9][0-9]*)*")


def parse_connections(text: str) -> dict[int, set[int]]:
    """Parse connection declarations into an undirected simple graph."""
    lines = text.splitlines()
    nonblank_indexes = [index for index, line in enumerate(lines) if line.strip()]
    if not nonblank_indexes:
        raise ValueError("connection input is empty")

    first = nonblank_indexes[0]
    last = nonblank_indexes[-1]
    if any(not lines[index].strip() for index in range(first, last + 1)):
        raise ValueError("blank lines are not allowed between declarations")

    graph: dict[int, set[int]] = {}
    for raw_line in lines[first : last + 1]:
        line = raw_line.strip()
        if _CONNECTION_LINE.fullmatch(line) is None:
            raise ValueError(f"invalid connection declaration: {raw_line!r}")

        source_text, neighbours_text = line.split("-", 1)
        source = int(source_text)
        graph.setdefault(source, set())
        for neighbour_text in neighbours_text.split(","):
            neighbour = int(neighbour_text)
            if source == neighbour:
                raise ValueError(f"self-loop is not allowed for node {source}")
            graph.setdefault(neighbour, set())
            graph[source].add(neighbour)
            graph[neighbour].add(source)

    return graph


def _distances(graph: dict[int, set[int]], start: int) -> dict[int, int]:
    distances = {start: 0}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        for neighbour in graph[node]:
            if neighbour not in distances:
                distances[neighbour] = distances[node] + 1
                queue.append(neighbour)
    return distances


def _grid_coordinates(
    graph: dict[int, set[int]], side: int
) -> dict[int, tuple[int, int]]:
    corners = [node for node, neighbours in graph.items() if len(neighbours) == 2]
    if len(corners) != 4:
        raise ValueError("topology does not have exactly four grid corners")

    origin = corners[0]
    from_origin = _distances(graph, origin)
    if len(from_origin) != len(graph):
        raise ValueError("connection graph is disconnected")

    corner_distances = sorted(from_origin[corner] for corner in corners)
    expected_corner_distances = [0, side - 1, side - 1, 2 * (side - 1)]
    if corner_distances != expected_corner_distances:
        raise ValueError("corner distances do not match a square grid")

    adjacent_corner = next(
        corner for corner in corners if from_origin[corner] == side - 1
    )
    from_adjacent_corner = _distances(graph, adjacent_corner)

    coordinates: dict[int, tuple[int, int]] = {}
    occupied: set[tuple[int, int]] = set()
    edge_length = side - 1
    for node in graph:
        row_numerator = from_origin[node] + from_adjacent_corner[node] - edge_length
        column_numerator = (
            from_origin[node] - from_adjacent_corner[node] + edge_length
        )
        if row_numerator % 2 or column_numerator % 2:
            raise ValueError("node distances do not define integral grid coordinates")

        coordinate = (row_numerator // 2, column_numerator // 2)
        row, column = coordinate
        if not (0 <= row < side and 0 <= column < side):
            raise ValueError("node lies outside the expected square grid")
        if coordinate in occupied:
            raise ValueError("multiple nodes occupy the same grid coordinate")
        coordinates[node] = coordinate
        occupied.add(coordinate)

    expected_coordinates = {
        (row, column) for row in range(side) for column in range(side)
    }
    if occupied != expected_coordinates:
        raise ValueError("nodes do not cover the expected square grid")

    return coordinates


def solve(text: str) -> int:
    """Return the label at the centre of a fully validated odd square grid."""
    graph = parse_connections(text)
    side = math.isqrt(len(graph))
    if side * side != len(graph):
        raise ValueError("node count is not a square")
    if side < 3 or side % 2 == 0:
        raise ValueError("grid side length must be odd and at least three")

    coordinates = _grid_coordinates(graph, side)
    node_at = {coordinate: node for node, coordinate in coordinates.items()}

    for node, (row, column) in coordinates.items():
        expected_neighbours = set()
        for row_offset, column_offset in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            neighbour_coordinate = (row + row_offset, column + column_offset)
            if neighbour_coordinate in node_at:
                expected_neighbours.add(node_at[neighbour_coordinate])
        if graph[node] != expected_neighbours:
            raise ValueError("connections do not match an orthogonal square grid")

    centre = side // 2
    return node_at[centre, centre]


def main(argv: list[str] | None = None) -> int:
    """Run the Part 1 solver and return a process exit status."""
    arguments = sys.argv[1:] if argv is None else argv
    if len(arguments) > 1:
        print("Error: usage: day6.py [input_path]", file=sys.stderr)
        return 2

    input_path = (
        Path(arguments[0])
        if arguments
        else Path(__file__).resolve().parent / "resources" / "day6_input.txt"
    )
    try:
        text = input_path.read_text(encoding="utf-8")
        answer = solve(text)
    except (OSError, UnicodeError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(f"Part 1: {answer}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
