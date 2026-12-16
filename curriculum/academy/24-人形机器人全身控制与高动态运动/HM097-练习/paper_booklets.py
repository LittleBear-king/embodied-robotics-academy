"""Two exact solvers for a fictional, static paper-booklet segmentation."""
from itertools import combinations


def need(ok, why):
    if not ok:
        raise RuntimeError(why)


def register(n, rows):
    if type(n) is not int or n < 0:
        raise ValueError("invalid page count")
    w = {}
    for i, j, value in rows:
        if type(i) is not int or type(j) is not int or not 0 <= i < j <= n:
            raise ValueError("invalid paper interval")
        if type(value) is not int:
            raise ValueError("noninteger paper score")
        if (i, j) in w:
            raise ValueError("duplicate paper interval")
        w[i, j] = value
    return w


def brute(n, w):
    if not n:
        return { (0,): 0 }
    paths = {}
    for mask in range(1 << (n-1)):
        p = (0, *(i for i in range(1, n) if mask & (1 << (i-1))), n)
        edges = tuple(zip(p, p[1:]))
        if all(e in w for e in edges):
            paths[p] = sum(w[e] for e in edges)
    return paths


def optimum(paths):
    if not paths:
        return None, set()
    d = min(paths.values())
    return d, {p for p, value in paths.items() if value == d}


def forward(n, w):
    values = [0] + [None]*n
    lists = [[(0,)]] + [[] for _ in range(n)]
    for j in range(1, n+1):
        for i in range(j):
            if values[i] is None or (i, j) not in w:
                continue
            score = values[i] + w[i, j]
            if values[j] is None or score < values[j]:
                values[j], lists[j] = score, []
            if score == values[j]:
                lists[j].extend((*p, j) for p in lists[i])
    return values, lists


def coarse_greedy(n, w):
    i, score = 0, 0
    while i < n:
        value, j = min((cost, end) for (start, end), cost in w.items() if start == i)
        i, score = j, score+value
    return score


def verify(n, w):
    values, lists = forward(n, w)
    for j, (cost, paths) in enumerate(zip(values, lists)):
        expected, ps = optimum(brute(j, w))
        need(cost == expected and set(paths) == ps, f"prefix {j} mismatch: {w}")
        need(len(paths) == len(ps), f"duplicate optimum at {j}")
        for p in paths:
            need(p[0] == 0 and p[-1] == j, "bad endpoints")
            edges = tuple(zip(p, p[1:]))
            need(all(i < k and (i, k) in w for i, k in edges), "not a permitted cut")
            need(sum(w[e] for e in edges) == cost, "witness cost")
    reached = {i for i, value in enumerate(values) if value is not None}
    need(0 in reached and all(j in reached for i, j in w if i in reached),
         "reachability certificate")
    need(all(values[j] - values[i] <= c for (i, j), c in w.items() if i in reached),
         "lower bound edge certificate")
    return values[-1], set(lists[-1])


def reject(f, message):
    try:
        f()
    except ValueError as exc:
        need(str(exc) == message, f"unexpected validation: {exc}")
    else:
        raise RuntimeError(f"not rejected: {message}")


def main():
    main_edges = [(i, i+1, 2) for i in range(4)]
    main_edges += [(0, 2, 1), (1, 3, 3), (2, 4, 4)]
    w = register(4, main_edges)
    best, witnesses = verify(4, w)
    need((best, witnesses) == (5, {(0, 2, 4), (0, 2, 3, 4)}), "fixed hand optimum")
    need(len(brute(4, w)) == 5 and (0, 4) not in brute(4, w), "missing edge not free")
    need(len({(0, 2, 4)}) != len(witnesses), "single predecessor misses tie")
    need(verify(2, {(1, 2): 0}) == (None, set()), "unreachable is not zero")
    need(verify(0, {}) == (0, {(0,)}), "empty valid cover")
    greedy_case = {(0, 1): 1, (1, 3): 9, (0, 2): 2, (2, 3): 1}
    need(coarse_greedy(3, greedy_case) == 10 and verify(3, greedy_case)[0] == 3,
         "local greedy counterexample")
    need(verify(2, {(0, 2): 2, (0, 1): 5, (1, 2): -10})[0] == -5,
         "negative suffix breaks prefix pruning")
    need(verify(3, {(0, 2): 1, (2, 3): 2}) == (3, {(0, 2, 3)}),
         "gap at boundary 1 not a global failure")
    reject(lambda: register(4, [(1, 2, 0), (1, 2, 0)]), "duplicate paper interval")
    reject(lambda: register(4, [(2, 2, 0)]), "invalid paper interval")
    reject(lambda: register(4, [(1, 2, 0.5)]), "noninteger paper score")
    edge_sets = trials = 0
    for n in range(5):
        edges = tuple(combinations(range(n+1), 2))
        for mask in range(1 << len(edges)):
            subset = [e for bit, e in enumerate(edges) if mask & (1 << bit)]
            edge_sets += 1
            for score in (lambda i, j: 0, lambda i, j: i + 2*j,
                          lambda i, j: ((3*i + 5*j) % 7) - 3):
                verify(n, {(i, j): score(i, j) for i, j in subset})
                trials += 1
    need((edge_sets, trials) == (1099, 3297), "finite scope")
    print("paper_pages=4 allowed_intervals=7 feasible_cuts=5 minimum=5")
    print("all_optima=0,2,3,4;0,2,4")
    print(f"finite_permission_sets={edge_sets} weighted_trials={trials}")
    print("controls=absent_edge,tie_loss,unreachable,empty,greedy,negative_suffix,prefix_gap,duplicate,interval,noninteger")
    print("fictional offline booklet combinatorics only")


if __name__ == "__main__":
    main()
