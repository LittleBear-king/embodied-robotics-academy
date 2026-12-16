"""Abstract arithmetic on invented figure cards. Standard library only."""
from fractions import Fraction as F
from itertools import product


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def fold(rule):
    if isinstance(rule, int):
        require(rule > 0, "nonpositive")
        return F(rule)
    mode, left, right = rule
    a, b = fold(left), fold(right)
    require(mode in {"serial", "parallel"}, "unknown-rule")
    return a + b if mode == "serial" else 1 / (1 / a + 1 / b)


def ledger(edges, left, right):
    boundary = {"L": F(left), "R": F(right)}
    nodes = set(boundary)
    for u, v, r in edges:
        require(r > 0 and u != v, "edge")
        nodes.update((u, v))
    reach = {"L"}
    for _ in nodes:
        for u, v, _ in edges:
            if u in reach or v in reach:
                reach.update((u, v))
    require(reach == nodes, "disconnected")
    inner = sorted(nodes - boundary.keys())
    grid = {u: {v: F(0) for v in inner + ["rhs"]} for u in inner}
    for a, b, r in edges:
        w = 1 / F(r)
        for u, v in ((a, b), (b, a)):
            if u not in grid:
                continue
            grid[u][u] += w
            if v in boundary:
                grid[u]["rhs"] += w * boundary[v]
            else:
                grid[u][v] -= w
    for i, u in enumerate(inner):
        pivot = grid[u][u]
        require(pivot != 0, "singular")
        grid[u] = {v: x / pivot for v, x in grid[u].items()}
        for v in inner[:i] + inner[i + 1:]:
            scale = grid[v][u]
            grid[v] = {w: x - scale * grid[u][w] for w, x in grid[v].items()}
    values = boundary | {u: grid[u]["rhs"] for u in inner}
    balance = dict.fromkeys(nodes, F(0))
    for u, v, r in edges:
        q = (values[u] - values[v]) / r
        balance[u] += q
        balance[v] -= q
    require(all(balance[u] == 0 for u in inner), "internal-residual")
    require(balance["L"] + balance["R"] == 0, "boundary-residual")
    return balance["L"], values


def test():
    size = 0
    for a, b, c, d in product(range(1, 5), repeat=4):
        edges = [("L", "U", a), ("U", "R", b), ("L", "V", c), ("V", "R", d)]
        r = fold(("parallel", ("serial", a, b), ("serial", c, d)))
        for left, right in ((0, 0), (2, 2), (1, 0), (0, 1), (4, -3), (1, -6)):
            amount, points = ledger(edges, left, right)
            require(amount == F(left - right, 1) / r, "boundary-mismatch")
            require(min(left, right) <= points["U"] <= max(left, right), "internal-range")
            size += 1
    first = ledger([("L", "M", 2), ("M", "R", 4), ("L", "R", 3)], 6, 0)
    second = ledger([("L", "M", 4), ("M", "R", 2), ("L", "R", 3)], 6, 0)
    require(first[0] == second[0] == 3, "alias-boundary")
    require((first[1]["M"], second[1]["M"]) == (4, 2), "alias-interior")
    for bad, name in (([], "disconnected"), ([("L", "R", 0)], "edge"), ([("L", "L", 1)], "edge")):
        try:
            ledger(bad, 0, 0)
        except ValueError as exc:
            require(str(exc) == name, "incorrect-reason")
        else:
            raise RuntimeError("negative control accepted")
    print(f"fictional paper networks: {size}; same boundary distinct interior: 1; negative controls: 3")


if __name__ == "__main__":
    test()
