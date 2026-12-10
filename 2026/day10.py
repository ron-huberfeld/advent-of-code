"""Advent of Code 2026 Day 10: robot shelter transport."""

from __future__ import annotations

import argparse
import sys
from array import array
from collections import deque
from heapq import heappop, heappush
from itertools import count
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


_DIRECTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))
_PAIR_PATTERN_LIMIT = 2_000_000


def _broadcast_components(
    lines: list[str],
    robots: list[tuple[int, int]],
    shelters: list[tuple[int, int]],
):
    """Build the independent walkable-component automata used by Part 2."""
    walkable = {
        (row, column)
        for row, line in enumerate(lines)
        for column, symbol in enumerate(line)
        if symbol != "#"
    }
    robot_set = set(robots)
    shelter_set = set(shelters)
    remaining = set(walkable)
    components = []

    while remaining:
        first = remaining.pop()
        cells = [first]
        queue = deque([first])
        while queue:
            row, column = queue.popleft()
            for dr, dc in _DIRECTIONS:
                neighbor = row + dr, column + dc
                if neighbor in remaining:
                    remaining.remove(neighbor)
                    cells.append(neighbor)
                    queue.append(neighbor)

        component_robots = robot_set.intersection(cells)
        if not component_robots:
            continue
        component_shelters = shelter_set.intersection(cells)
        if len(component_shelters) < len(component_robots):
            raise ValueError("not all robots can reach distinct shelters")

        cells.sort()
        cell_for = {coordinate: index for index, coordinate in enumerate(cells)}
        transitions = []
        predecessors = []
        for dr, dc in _DIRECTIONS:
            direction = []
            reverse = [[] for _ in cells]
            for source, (row, column) in enumerate(cells):
                destination = cell_for.get((row + dr, column + dc), source)
                direction.append(destination)
                reverse[destination].append(source)
            transitions.append(tuple(direction))
            predecessors.append(tuple(tuple(items) for items in reverse))

        components.append(
            {
                "start": tuple(sorted(cell_for[position] for position in component_robots)),
                "shelters": frozenset(cell_for[position] for position in component_shelters),
                "transitions": tuple(transitions),
                "predecessors": tuple(predecessors),
            }
        )

    return components


def _single_distances(component) -> array:
    """Return ordinary grid distances to the nearest shelter."""
    size = len(component["transitions"][0])
    distances = array("i", [-1]) * size
    queue = deque()
    for shelter in component["shelters"]:
        distances[shelter] = 0
        queue.append(shelter)
    while queue:
        target = queue.popleft()
        for direction in range(4):
            for source in component["predecessors"][direction][target]:
                if distances[source] < 0:
                    distances[source] = distances[target] + 1
                    queue.append(source)
    return distances


def _pair_pattern(first, second) -> array:
    """Exact reverse BFS for two independent one-robot automata."""
    second_size = len(second["transitions"][0])
    size = len(first["transitions"][0]) * second_size
    distances = array("i", [-1]) * size
    queue = deque()
    for first_goal in first["shelters"]:
        offset = first_goal * second_size
        for second_goal in second["shelters"]:
            state = offset + second_goal
            distances[state] = 0
            queue.append(state)

    while queue:
        state = queue.popleft()
        first_target, second_target = divmod(state, second_size)
        next_distance = distances[state] + 1
        for direction in range(4):
            for first_source in first["predecessors"][direction][first_target]:
                offset = first_source * second_size
                for second_source in second["predecessors"][direction][second_target]:
                    predecessor = offset + second_source
                    if distances[predecessor] < 0:
                        distances[predecessor] = next_distance
                        queue.append(predecessor)
    return distances


def _move_component(component, occupied: tuple[int, ...], direction: int) -> tuple[int, ...]:
    """Apply one simultaneous command, including vacancy-chain movement."""
    transitions = component["transitions"][direction]
    occupied_set = set(occupied)
    movable = {position for position in occupied if transitions[position] != position}
    while True:
        blocked = {
            position
            for position in movable
            if transitions[position] in occupied_set and transitions[position] not in movable
        }
        if not blocked:
            break
        movable.difference_update(blocked)
    return tuple(
        sorted(transitions[position] if position in movable else position for position in occupied)
    )


def minimum_broadcast_instructions(region_text: str) -> int:
    """Return the fewest simultaneous direction broadcasts for one region."""
    lines, robots, shelters = _parse_region(region_text)
    components = _broadcast_components(lines, robots, shelters)
    start = tuple(component["start"] for component in components)

    single_distances = tuple(_single_distances(component) for component in components)
    for component_index, occupied in enumerate(start):
        if any(single_distances[component_index][position] < 0 for position in occupied):
            raise ValueError("broadcast goal unreachable")

    singleton_indices = [index for index, occupied in enumerate(start) if len(occupied) == 1]
    patterns = []
    for offset, first_index in enumerate(singleton_indices):
        first = components[first_index]
        first_size = len(first["transitions"][0])
        for second_index in singleton_indices[offset + 1 :]:
            second = components[second_index]
            second_size = len(second["transitions"][0])
            if first_size * second_size > _PAIR_PATTERN_LIMIT:
                continue
            distances = _pair_pattern(first, second)
            initial = start[first_index][0] * second_size + start[second_index][0]
            if distances[initial] < 0:
                raise ValueError("broadcast goal unreachable")
            patterns.append((first_index, second_index, second_size, distances))

    def is_goal(state) -> bool:
        return all(
            set(occupied).issubset(components[index]["shelters"])
            for index, occupied in enumerate(state)
        )

    def heuristic(state) -> int:
        estimate = 0
        for component_index, occupied in enumerate(state):
            estimate = max(
                estimate,
                *(single_distances[component_index][position] for position in occupied),
            )
        for first_index, second_index, second_size, distances in patterns:
            pair_state = state[first_index][0] * second_size + state[second_index][0]
            pair_distance = distances[pair_state]
            if pair_distance < 0:
                return -1
            estimate = max(estimate, pair_distance)
        return estimate

    initial_estimate = heuristic(start)
    if initial_estimate < 0:
        raise ValueError("broadcast goal unreachable")
    frontier = [(initial_estimate, 0, 0, start)]
    sequence = count(1)
    best = {start: 0}

    while frontier:
        _, negative_distance, _, state = heappop(frontier)
        distance = -negative_distance
        if best.get(state) != distance:
            continue
        if is_goal(state):
            return distance
        for direction in range(4):
            next_state = tuple(
                _move_component(component, state[index], direction)
                for index, component in enumerate(components)
            )
            if next_state == state:
                continue
            next_distance = distance + 1
            if next_distance >= best.get(next_state, next_distance + 1):
                continue
            estimate = heuristic(next_state)
            if estimate < 0:
                continue
            best[next_state] = next_distance
            heappush(
                frontier,
                (next_distance + estimate, -next_distance, next(sequence), next_state),
            )

    raise ValueError("broadcast goal unreachable")


def solve_part2(text: str) -> int:
    """Return the product of the minimum broadcast counts for all regions."""
    normalized = _normalize(text)
    result = 1
    for region in normalized.split("\n\n"):
        result *= minimum_broadcast_instructions(region)
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Solve Advent of Code 2026 Day 10")
    parser.add_argument("--part", type=int, choices=(1, 2), default=1)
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
        answer = solve(text) if arguments.part == 1 else solve_part2(text)
    except (OSError, UnicodeError, ValueError) as error:
        parser.error(str(error))
    print(f"Part {arguments.part}: {answer}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
