"""Exhaustive paper arithmetic over symbolic sites; no backend execution."""
from itertools import product


LOCAL = "P"
REMOTE = "Q"
COST = ({"P": 8, "Q": 3}, {"P": 7, "Q": 2}, {"P": 2})


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def accounting(route, boundary, start=LOCAL, finish=LOCAL):
    need(len(route) == len(COST), "wrong route length")
    need(type(boundary) is int and boundary >= 0, "wrong crossing cost")
    need(start in {LOCAL, REMOTE} and finish in {LOCAL, REMOTE}, "unknown endpoint")
    need(all(site in COST[i] for i, site in enumerate(route)), "unsupported placement")
    path = (start,) + route + (finish,)
    crosses = sum(a != b for a, b in zip(path, path[1:]))
    compute = sum(COST[i][site] for i, site in enumerate(route))
    return compute, crosses, crosses * boundary, compute + crosses * boundary


def evaluate(boundary):
    return {route: accounting(route, boundary) for route in product(*COST)}


def minima(result):
    score = min(row[-1] for row in result.values())
    return sorted(route for route in result if result[route][-1] == score)


def main():
    low = evaluate(3)
    expected = {
        ("P", "P", "P"): (17, 0, 0, 17),
        ("P", "Q", "P"): (12, 2, 6, 18),
        ("Q", "P", "P"): (12, 2, 6, 18),
        ("Q", "Q", "P"): (7, 2, 6, 13),
    }
    need(low == expected, "hand enumerated control")
    need(minima(low) == [("Q", "Q", "P")], "low crossing")
    need(minima(evaluate(6)) == [("P", "P", "P")], "high crossing")
    need(minima(evaluate(5)) == [("P", "P", "P"), ("Q", "Q", "P")], "tie retained")
    need(accounting(("Q", "Q", "P"), 3, start="Q") == (7, 1, 3, 10), "changed source")
    for route, cross, reason in [
        (("Q", "Q", "Q"), 3, "unsupported placement"),
        (("P", "P"), 3, "wrong route length"),
        (("Q", "Q", "P"), -1, "wrong crossing cost"),
    ]:
        try:
            accounting(route, cross)
        except ValueError as err:
            need(str(err) == reason, "wrong rejection")
        else:
            raise RuntimeError("negative case not rejected")
    print("crossing=3: PPP=17 PQP=18 QPP=18 QQP=13; cheaper site pair wins")
    print("crossing=5: PPP and QQP tie at 17; crossing=6: PPP wins")
    print("source changed to Q: QQP total=10; unsupported/length/negative rejected")
    print("paper arithmetic only; no accelerator, model, network, or hardware execution")


if __name__ == "__main__":
    main()
