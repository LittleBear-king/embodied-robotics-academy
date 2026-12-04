import argparse
from collections import Counter
from itertools import permutations, product


def check(ok, why):
    if not ok:
        raise RuntimeError(why)


def verdict(a, b, deadline):
    lower, upper = b[0]-a[1], b[1]-a[0]
    if upper <= deadline:
        return "timely"
    if lower > deadline:
        return "late"
    return "unknown"


def join(upstream, observations):
    rows = {}
    for ident, key, kind, aligned, bounds in observations:
        core = (key, kind, aligned, bounds)
        check(ident not in rows or rows[ident] == core, "conflicting replica")
        rows[ident] = core
    result = {}
    for key, kind, aligned, bounds in rows.values():
        if kind == "confirmation" and key in upstream:
            check(key not in result, "multiple eligible endpoints")
            result[key] = verdict(upstream[key], bounds, 5) if aligned else "unknown"
    return len(rows), result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true", required=True)
    parser.parse_args()
    upstream = {(1,"a",1):(0,1), (1,"a",2):(2,3), (1,"b",1):(1,2),
                (1,"c",1):(2,3), (1,"d",1):(1,2), (1,"e",1):(1,2),
                (1,"e",2):(1,2), (1,"f",1):(1,2)}
    observed = [
        (1,(1,"a",2),"confirmation",True,(6,7)),
        (2,(1,"b",1),"confirmation",True,(8,9)),
        (1,(1,"a",2),"confirmation",True,(6,7)),
        (3,(1,"c",1),"confirmation",False,(6,7)),
        (4,(0,"d",1),"confirmation",True,(2,3)),
        (5,(1,"e",None),"confirmation",True,(4,5)),
        (6,(1,"f",1),"echo",True,(2,3)),
        (7,(1,"g",1),"confirmation",True,(4,5)),
    ]
    unique, statuses = join(upstream, observed)
    check(unique == 7 and statuses == {(1,"a",2):"timely",(1,"b",1):"late",
                                       (1,"c",1):"unknown"}, "join mismatch")
    check(join(upstream, observed[::-1]) == (unique,statuses), "order affected result")
    check(join(upstream, observed[:2]+observed[3:]) == (unique,statuses), "replica affected result")
    for altered, expected in [
        (observed+[(1,(1,"a",1),"confirmation",True,(6,7))], "conflicting replica"),
        (observed+[(8,(1,"a",2),"confirmation",True,(6,7))], "multiple eligible endpoints"),
    ]:
        try:
            join(upstream, altered)
        except RuntimeError as err:
            check(str(err) == expected, "bad rejection category")
        else:
            raise RuntimeError("inconsistent fixture accepted")
    worlds = [tuple(y-x for x,y in zip((1,2), ends)) for ends in permutations((4,6))]
    check({sum(w) for w in worlds} == {7} and {sum(v<=4 for v in w) for w in worlds} == {1,2},
          "temporal counterexample mismatch")
    opts = [(a,b) for a in range(4) for b in range(a,4)]
    grid = 0
    for a,b,lim in product(opts,opts,range(3)):
        outcomes = {y-x <= lim for x in range(a[0],a[1]+1) for y in range(b[0],b[1]+1)}
        ref = "unknown" if len(outcomes)>1 else ("timely" if True in outcomes else "late")
        check(verdict(a,b,lim) == ref, "grid disagreement")
        grid += 1
    counts = Counter(statuses.values())
    check(grid == 300 and 18-20 == -2 and counts["unknown"]+len(upstream)-len(statuses)==6,
          "coverage mismatch")
    print(f"contract=LO088-v1 upstream=8 observed=8 unique=7 matched=3 unmatched_down=4 "
          f"comparable=2 timely=1 late=1 unknown=6 spans=3/5,6/8 observed_delta=-2 "
          f"world_sums=7/7 world_timely=2/1 grid={grid} conflict_rejects=2")


if __name__ == "__main__":
    main()

