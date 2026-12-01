"""Synthetic point vs heading graphs; no Nav2 or device."""
from heapq import heappop, heappush
from itertools import count
import sys
import unittest


GRID = ("1111", "1911", "1111")
DIR = ((1, 0), (0, 1), (-1, 0), (0, -1))
BAYS = frozenset({(0, 1), (0, 0)})
PAIR = ((0, 1), (3, 0))


def terrain(pos):
    x, y = pos
    if 0 <= y < len(GRID) and 0 <= x < len(GRID[y]):
        return int(GRID[y][x])
    return None


def moves(state, bays):
    x, y = state[:2]
    heading = state[2] if len(state) == 3 else None
    steps = enumerate(DIR) if heading is None else ((heading, DIR[heading]),)
    for _, (dx, dy) in steps:
        cell = (x + dx, y + dy)
        price = terrain(cell)
        if price is not None:
            yield (cell if heading is None else (*cell, heading)), price
    if heading is not None and (x, y) in bays:
        for dh in (-1, 1):
            yield (x, y, (heading + dh) % 4), 2


def solve(start, goal, bays=frozenset()):
    tickets = count()
    heap = [(0, next(tickets), start)]
    best, parent = {start: 0}, {}
    settled = 0
    while heap:
        cost, _, here = heappop(heap)
        if cost != best[here]:
            continue
        settled += 1
        if here == goal:
            path = [here]
            while here in parent:
                here = parent[here]
                path.append(here)
            return cost, settled, tuple(reversed(path))
        for there, price in moves(here, bays):
            new = cost + price
            if there not in best or new < best[there]:
                best[there], parent[there] = new, here
                heappush(heap, (new, next(tickets), there))
    return None, settled, ()


class Test(unittest.TestCase):
    def test_point_exact_lower_bound_and_weight(self):
        cost, settled, path = solve(*PAIR)
        self.assertEqual(cost, 4)
        self.assertEqual((path[0], path[-1]), PAIR)
        self.assertEqual(tuple(abs(a-u)+abs(b-v) for (a,b),(u,v) in zip(path,path[1:])), (1,)*4)
        self.assertEqual(sum(int(GRID[y][x]) for x, y in path[1:]), 4)
        self.assertNotIn((1, 1), path)
        self.assertGreaterEqual(settled, len(path))

    def test_only_east_row_reachable_without_turns(self):
        self.assertEqual(solve((0, 1, 0), (3, 0, 0)), (None, 4, ()))

    def test_two_required_yaw_turns_and_translation(self):
        cost, settled, path = solve((0, 1, 0), (3, 0, 0), BAYS)
        self.assertEqual(cost, 8)
        self.assertEqual(path, ((0, 1, 0), (0, 1, 3), (0, 0, 3), (0, 0, 0),
                                (1, 0, 0), (2, 0, 0), (3, 0, 0)))
        self.assertGreaterEqual(settled, len(path))
        self.assertIsNone(solve((0, 1, 0), (3, 0, 3), BAYS)[0])

    def test_split_cost_and_heading_projection(self):
        point = solve(*PAIR)[2]
        oriented = solve((0, 1, 0), (3, 0, 0), BAYS)[2]
        pure_translation = tuple(b[:2] for a, b in zip(oriented, oriented[1:]) if a[:2] != b[:2])
        self.assertEqual(pure_translation, point[1:])
        self.assertEqual(sum(int(GRID[y][x]) for x,y in pure_translation), 4)


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        print("point", solve(*PAIR))
        print("forward, no bays", solve((0, 1, 0), (3, 0, 0)))
        print("forward plus turn bays", solve((0, 1, 0), (3, 0, 0), BAYS))
    else:
        raise SystemExit("usage: heading_search.py [--test]")
