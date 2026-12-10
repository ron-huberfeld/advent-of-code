"""Advent of Code 2026 Day 10: robot shelter transport."""

from __future__ import annotations

import argparse
import sys
from collections import deque
from pathlib import Path


class _Edge:
    __slots__ = ("to", "reverse", "capacity", "cost")

    def __init__(self, to: int, reverse: int, capacity: int, cost: int) -> None:
        self.to = to
        self.reverse = reverse
        self.capacity = capacity
        self.cost = cost


def _add_edge(graph: list[list[_Edge]], start: int, end: int, capacity: int, cost: int) -> None:
    forward = _Edge(end, len(graph[end]), capacity, cost)
    reverse = _Edge(start, len(graph[start]), 0, -cost)
    graph[start].append(forward)
    graph[end].append(reverse)


def _normalize(text: str) -> str:
    if not isinstance(text, str):
        raise ValueError("input must be text")
    normalized = text.replace("\r\n", "\n")
    if "\r" in normalized:
        raise ValueError("bare carriage returns are not allowed")
    if normalized.endswith("\n"):
        normalized = normalized[:-1]
    if not normalized:
        raise ValueError("input must not be empty")
    return normalized


def _parse_region(region_text: str) -> tuple[list[str], list[tuple[int, int]], list[tuple[int, int]]]:
    normalized = _normalize(region_text)
    lines = normalized.split("\n")
    width = len(lines[0])
    if width == 0 or any(len(line) != width for line in lines):
        raise ValueError("regions must be nonempty rectangular grids")
    if any(symbol not in "#.@S" for line in lines for symbol in line):
        raise ValueError("regions may contain only '#', '.', '@', and 'S'")

    robots: list[tuple[int, int]] = []
    shelters: list[tuple[int, int]] = []
    for row, line in enumerate(lines):
        for column, symbol in enumerate(line):
            if symbol == "@":
                robots.append((row, column))
            elif symbol == "S":
                shelters.append((row, column))

    if not robots:
        raise ValueError("each region must contain at least one robot")
    if len(shelters) < len(robots):
        raise ValueError("each region needs at least as many shelters as robots")
    return lines, robots, shelters


def _shortest_residual_path(graph: list[list[_Edge]], source: int) -> tuple[list[int | None], list[int], list[int]]:
    """Find residual shortest paths with SPFA, including negative reverse arcs."""
    distances: list[int | None] = [None] * len(graph)
    previous_nodes = [-1] * len(graph)
    previous_edges = [-1] * len(graph)
    queued = [False] * len(graph)
    queue = deque([source])
    distances[source] = 0
    queued[source] = True

    while queue:
        node = queue.popleft()
        queued[node] = False
        distance = distances[node]
        assert distance is not None
        for edge_index, edge in enumerate(graph[node]):
            if edge.capacity == 0:
                continue
            candidate = distance + edge.cost
            old_distance = distances[edge.to]
            if old_distance is not None and candidate >= old_distance:
                continue
            distances[edge.to] = candidate
            previous_nodes[edge.to] = node
            previous_edges[edge.to] = edge_index
            if not queued[edge.to]:
                queue.append(edge.to)
                queued[edge.to] = True

    return distances, previous_nodes, previous_edges


def minimum_instructions(region_text: str) -> int:
    """Return the minimum number of one-robot moves for one region."""
    lines, robots, shelters = _parse_region(region_text)
    coordinates = [
        (row, column)
        for row, line in enumerate(lines)
        for column, symbol in enumerate(line)
        if symbol != "#"
    ]
    node_for = {coordinate: node for node, coordinate in enumerate(coordinates)}
    source = len(coordinates)
    sink = source + 1
    graph: list[list[_Edge]] = [[] for _ in range(sink + 1)]
    robot_count = len(robots)

    for row, column in coordinates:
        start = node_for[(row, column)]
        for dr, dc in ((1, 0), (0, 1)):
            neighbor = (row + dr, column + dc)
            if neighbor not in node_for:
                continue
            end = node_for[neighbor]
            _add_edge(graph, start, end, robot_count, 1)
            _add_edge(graph, end, start, robot_count, 1)

    for robot in robots:
        _add_edge(graph, source, node_for[robot], 1, 0)
    for shelter in shelters:
        _add_edge(graph, node_for[shelter], sink, 1, 0)

    total_cost = 0
    for _ in range(robot_count):
        distances, previous_nodes, previous_edges = _shortest_residual_path(graph, source)
        sink_distance = distances[sink]
        if sink_distance is None:
            raise ValueError("not all robots can reach distinct shelters")

        node = sink
        while node != source:
            previous = previous_nodes[node]
            edge_index = previous_edges[node]
            if previous < 0 or edge_index < 0:
                raise ValueError("not all robots can reach distinct shelters")
            edge = graph[previous][edge_index]
            edge.capacity -= 1
            graph[node][edge.reverse].capacity += 1
            node = previous
        total_cost += sink_distance

    return total_cost


def solve(text: str) -> int:
    """Return the product of the minimum instruction counts for all regions."""
    normalized = _normalize(text)
    regions = normalized.split("\n\n")
    result = 1
    for region in regions:
        result *= minimum_instructions(region)
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Solve Advent of Code 2026 Day 10 Part 1")
    parser.add_argument(
        "input_path",
        nargs="?",
        type=Path,
        default=Path(__file__).resolve().parent / "resources" / "day10_input.txt",
        help="input file (default: resources/day10_input.txt beside this script)",
    )
    try:
        arguments = parser.parse_args(argv)
        text = arguments.input_path.read_text(encoding="ascii")
        answer = solve(text)
    except (OSError, UnicodeError, ValueError) as error:
        parser.error(str(error))
    print(f"Part 1: {answer}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
