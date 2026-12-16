from heapq import heappop, heappush
from itertools import permutations, product


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate(ids, priority, edges):
    require(bool(ids) and len(ids) == len(set(ids)), "identity")
    roster = set(ids)
    require(set(priority) == roster and all(type(x) is int for x in priority.values()),
            "priority")
    require(len(edges) == len(set(edges)), "duplicate edge")
    require(all(a in roster and b in roster and a != b for a, b in edges),
            "endpoint")


def enumerate_orders(ids, priority, edges):
    validate(ids, priority, edges)
    order_key = lambda v: (-priority[v], v)
    best = None
    score = None
    for candidate in permutations(ids):
        position = {v: i for i, v in enumerate(candidate)}
        if all(position[a] < position[b] for a, b in edges):
            sig = tuple(map(order_key, candidate))
            if score is None or sig < score:
                best, score = candidate, sig
    return best


def frontier_order(ids, priority, edges):
    validate(ids, priority, edges)
    outgoing = {v: [] for v in ids}
    degree = dict.fromkeys(ids, 0)
    for a, b in edges:
        outgoing[a].append(b)
        degree[b] += 1
    heap = []
    for v in ids:
        if not degree[v]:
            heappush(heap, (-priority[v], v))
    sequence = []
    while heap:
        _, v = heappop(heap)
        sequence.append(v)
        for w in outgoing[v]:
            degree[w] -= 1
            if not degree[w]:
                heappush(heap, (-priority[w], w))
    return tuple(sequence) if len(sequence) == len(ids) else None


def main():
    ids = ("A", "B", "C")
    cases = (
        (ids, {"A": 0, "B": 5, "C": 3}, [("A", "B")], ("C", "A", "B")),
        (ids, {"A": 0, "B": 5, "C": 3}, [("A", "B"), ("B", "A")], None),
        (ids[::-1], {"A": 0, "B": 0, "C": 0}, [], ids),
        (ids, {"A": 0, "B": 0, "C": 6}, [("A", "B"), ("B", "C")], ids),
        (("A",), {"A": 6}, [], ("A",)),
    )
    for names, pri, es, expected in cases:
        require(enumerate_orders(names, pri, es) == frontier_order(names, pri, es)
                == expected, "worked")
    total = 0
    for n in range(1, 5):
        names = tuple("ABCD"[:n])
        arcs = tuple(permutations(names, 2))
        for flags in product((0, 1), repeat=len(arcs)):
            es = [pair for bit, pair in zip(flags, arcs) if bit]
            for weights in product((0, 1), repeat=n):
                pri = dict(zip(names, weights))
                require(enumerate_orders(names, pri, es) == frontier_order(names, pri, es),
                        "finite disagreement")
                total += 1
    for method in (enumerate_orders, frontier_order):
        for names, pri, es in (
            (("A", "A"), {"A": 1}, []),
            (ids, dict.fromkeys(ids, 0), [("A", "B"), ("A", "B")]),
            (ids, dict.fromkeys(ids, 0), [("A", "Q")]),
            (ids, dict.fromkeys(ids, 0), [("A", "A")]),
            (ids, {"A": 1}, []),
        ):
            try:
                method(names, pri, es)
            except ValueError:
                pass
            else:
                raise RuntimeError("invalid input accepted")
    print(f"worked=5 finite_cases={total} negatives=10 exact=1")


if __name__ == "__main__":
    main()
