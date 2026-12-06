"""Advent of Code 2026, Day 6."""

from __future__ import annotations

import argparse
import math
import re
import sys
from collections import deque
from collections.abc import Mapping
from pathlib import Path
from typing import NoReturn


_CONNECTION_LINE = re.compile(r"[1-9][0-9]*-(?:[1-9][0-9]*)(?:,[1-9][0-9]*)*")
_DEFAULT_ANCHORS = {1: (47, 30), 2: (29, 59), 3: (56, 35)}


class _ArgumentParser(argparse.ArgumentParser):
    """Convert expected command-line errors into a return status from main."""

    def error(self, message: str) -> NoReturn:
        raise ValueError(message)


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


def _validated_coordinates(text: str) -> dict[int, tuple[int, int]]:
    """Return coordinates for every node after fully validating the grid."""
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

    return coordinates


def solve(text: str) -> int:
    """Return the label at the centre of a fully validated odd square grid."""
    coordinates = _validated_coordinates(text)
    side = math.isqrt(len(coordinates))
    node_at = {coordinate: node for node, coordinate in coordinates.items()}

    centre = side // 2
    return node_at[centre, centre]


def _transform(coordinate: tuple[int, int], symmetry: int) -> tuple[int, int]:
    """Apply one of the eight axis-aligned square-lattice symmetries."""
    row, column = coordinate
    return (
        (row, column),
        (row, -column),
        (-row, column),
        (-row, -column),
        (column, row),
        (column, -row),
        (-column, row),
        (-column, -row),
    )[symmetry]


def _validated_anchors(
    anchors: Mapping[int, tuple[int, int]] | None,
) -> dict[int, tuple[int, int]]:
    """Validate and normalize the three externally supplied anchor coordinates."""
    candidate = _DEFAULT_ANCHORS if anchors is None else anchors
    if not isinstance(candidate, Mapping) or any(label not in candidate for label in (1, 2, 3)):
        raise ValueError("anchors must provide integer coordinate pairs for labels 1, 2, and 3")

    normalized: dict[int, tuple[int, int]] = {}
    for label in (1, 2, 3):
        coordinate = candidate[label]
        if (
            not isinstance(coordinate, (tuple, list))
            or len(coordinate) != 2
            or any(type(value) is not int for value in coordinate)
        ):
            raise ValueError(
                "anchors must provide integer coordinate pairs for labels 1, 2, and 3"
            )
        normalized[label] = coordinate[0], coordinate[1]
    return normalized


def solve_part2(
    text: str,
    target: int = 2026,
    anchors: Mapping[int, tuple[int, int]] | None = None,
) -> tuple[int, int]:
    """Locate target after uniquely aligning the grid to three fixed anchors."""
    fixed = _validated_anchors(anchors)
    coordinates = _validated_coordinates(text)
    if type(target) is not int or target <= 0:
        raise ValueError("target must be a positive integer label")
    required_labels = {1, 2, 3, target}
    if not required_labels.issubset(coordinates):
        raise ValueError("the grid does not contain every anchor and target label")

    alignments: list[tuple[int, int, int]] = []
    for symmetry in range(8):
        transformed_anchor = _transform(coordinates[1], symmetry)
        translation = (
            fixed[1][0] - transformed_anchor[0],
            fixed[1][1] - transformed_anchor[1],
        )
        if all(
            (
                _transform(coordinates[label], symmetry)[0] + translation[0],
                _transform(coordinates[label], symmetry)[1] + translation[1],
            )
            == fixed[label]
            for label in (1, 2, 3)
        ):
            alignments.append((symmetry, translation[0], translation[1]))

    if len(alignments) != 1:
        raise ValueError("anchor positions do not define exactly one grid orientation")

    symmetry, row_translation, column_translation = alignments[0]
    transformed_target = _transform(coordinates[target], symmetry)
    return (
        transformed_target[0] + row_translation,
        transformed_target[1] + column_translation,
    )


def main(argv: list[str] | None = None) -> int:
    """Run the selected solver and return a process exit status."""
    parser = _ArgumentParser()
    parser.add_argument("--part", choices=(1, 2), default=1, type=int)
    parser.add_argument("input_path", nargs="?", type=Path)
    try:
        arguments = parser.parse_args(sys.argv[1:] if argv is None else argv)
    except ValueError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    input_path = arguments.input_path or (
        Path(__file__).resolve().parent / "resources" / "day6_input.txt"
    )
    try:
        text = input_path.read_text(encoding="utf-8")
        if arguments.part == 1:
            print(f"Part 1: {solve(text)}")
        else:
            row, column = solve_part2(text)
            print(f"Part 2: {row},{column}")
    except (OSError, UnicodeError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
