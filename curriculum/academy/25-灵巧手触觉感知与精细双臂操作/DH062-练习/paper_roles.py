from itertools import product
import json


def allowed(mask, r):
    return bool(mask & (1 << r))


def exhaustive(cost, masks, edits, limit):
    feasible = []
    for route in product((0, 1), repeat=len(cost)):
        if any(not allowed(mask, r) for mask, r in zip(masks, route)):
            continue
        pairs = list(zip(route, route[1:]))
        if sum(a != b for a, b in pairs) > limit:
            continue
        tolls = [edits[i][a][b] for i, (a, b) in enumerate(pairs)]
        if None in tolls:
            continue
        feasible.append((sum(row[r] for row, r in zip(cost, route)) + sum(tolls), route))
    return min(feasible, default=None)


def dynamic(cost, masks, edits, limit):
    table = {(r, 0): (cost[0][r], (r,)) for r in (0, 1) if allowed(masks[0], r)}
    for i in range(1, len(cost)):
        fresh = {}
        for (p, previous), (value, prefix) in table.items():
            for r in (0, 1):
                swap = previous + int(p != r)
                toll = edits[i - 1][p][r]
                if swap > limit or toll is None or not allowed(masks[i], r):
                    continue
                key = r, swap
                candidate = value + cost[i][r] + toll, (*prefix, r)
                if key not in fresh or candidate < fresh[key]:
                    fresh[key] = candidate
        table = fresh
    return min(table.values(), default=None)


def require(ok, label):
    if not ok:
        raise RuntimeError(label)


def main():
    a = ((0, 4), (3, 0), (0, 4))
    symmetric = ((0, 2), (2, 0))
    asymmetric = ((0, 1), (4, 0))
    prohibited = ((0, None), (1, 0))
    examples = (((0, 4), (3, 0), (0, 4), (1, 1)),
                ((0, 0), (0, 0), (0, 0), (0, 0)),
                ((2, 1), (4, 0), (0, 5), (1, 2)))
    count = 0
    for masks, costs, edge, limit in product(product(range(4), repeat=4),
                                            examples, (symmetric, asymmetric, prohibited),
                                            range(4)):
        edges = (edge, symmetric, edge)
        args = costs, masks, edges, limit
        require(exhaustive(*args) == dynamic(*args), f"method mismatch {args}")
        count += 1

    controls = (
        (dynamic(a, (3, 3, 3), (symmetric,) * 2, 2) == (3, (0, 0, 0)), "greedy not optimal"),
        (dynamic(a, (3, 2, 3), (symmetric,) * 2, 2) == (4, (0, 1, 0)), "forced middle"),
        (dynamic(a, (1, 2, 1), (symmetric,) * 2, 1) is None, "budget prevents route"),
        (dynamic(a, (1, 2, 3), (prohibited, symmetric), 2) is None, "hard directed edge"),
        (dynamic(a, (3, 0, 3), (symmetric,) * 2, 2) is None, "empty phase"),
        (dynamic(((0, 0),) * 3, (3, 3, 3), (((0, 0), (0, 0)),) * 2, 2)
         == (0, (0, 0, 0)), "full lexicographic tie"),
        (dynamic(((0, 0), (4, 0), (0, 0), (0, 0)), (1, 3, 1, 2),
                 (((0, 1), (1, 0)),) * 3, 2) == (5, (0, 0, 0, 1)),
         "cheaper prefix depletes budget"),
        (dynamic(((1, 7), (1, 7)), (3, 3), (symmetric,), 0) == (2, (0, 0)),
         "zero budget is not infeasible"),
    )
    for ok, label in controls:
        require(ok, label)
    print(json.dumps({"cases": count, "controls": len(controls),
                      "tracks": ["complete_enumeration", "budget_state_dp"],
                      "scope": "fictional_editors"}, sort_keys=True))


if __name__ == "__main__":
    main()
