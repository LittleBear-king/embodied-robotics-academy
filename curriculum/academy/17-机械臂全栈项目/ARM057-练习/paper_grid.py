"""Synthetic finite worksheet graph only; Python integer costs and counters."""
from dataclasses import dataclass
from heapq import heappush, heappop

WIDTH, HEIGHT = 7, 5
START, GOAL = (0, 2), (6, 2)
STEPS = ((1, 0), (0, 1), (0, -1), (-1, 0))


@dataclass(frozen=True)
class Result:
    status: str
    inspected: int
    path: tuple = ()


def available(p, blocked):
    return 0 <= p[0] < WIDTH and 0 <= p[1] < HEIGHT and p not in blocked


def paper_plan(blocked, mode, budget=None):
    if mode not in ('direct', 'layers', 'astar'):
        raise ValueError('unknown worksheet method')
    if budget is not None and (type(budget) is not int or budget < 0):
        raise ValueError('budget must be a nonnegative integer')
    if not available(START, blocked) or not available(GOAL, blocked):
        return Result('input_rejected', 0)
    if mode == 'direct':
        path = []
        for x in range(WIDTH):
            if budget is not None and len(path) >= budget:
                return Result('budget_unknown', len(path))
            p = (x, START[1])
            if not available(p, blocked):
                return Result('candidate_blocked', len(path)+1)
            path.append(p)
        return Result('verified_candidate', len(path), tuple(path))

    def estimate(p):
        return abs(GOAL[0]-p[0])+abs(GOAL[1]-p[1]) if mode == 'astar' else 0

    seen = {START: 0}
    parent = {}
    frontier = [(estimate(START), estimate(START), 0, 0, START)]
    ticket, inspected = 0, 0
    while frontier:
        _, _, _, cost, p = heappop(frontier)
        if seen[p] != cost:
            continue
        if budget is not None and inspected >= budget:
            return Result('budget_unknown', inspected)
        inspected += 1
        if p == GOAL:
            path = [p]
            while path[-1] != START:
                path.append(parent[path[-1]])
            return Result('verified_candidate', inspected, tuple(reversed(path)))
        for dx, dy in STEPS:
            q = (p[0]+dx, p[1]+dy)
            next_cost = cost + 1
            if not available(q, blocked) or next_cost >= seen.get(q, WIDTH*HEIGHT):
                continue
            seen[q] = next_cost
            parent[q] = p
            h = estimate(q)
            ticket += 1
            heappush(frontier, (next_cost+h, h, ticket, next_cost, q))
    return Result('graph_exhausted', inspected)
