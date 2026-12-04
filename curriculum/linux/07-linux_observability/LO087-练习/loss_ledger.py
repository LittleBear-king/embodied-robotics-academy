import argparse
from collections import Counter
from itertools import product


def check(ok, why):
    if not ok:
        raise RuntimeError(why)


def counter_delta(first, last):
    if first is None or last is None or first[0] != last[0] or last[1] < first[1]:
        return None
    return last[1] - first[1]


def hist(notes, axis):
    index = 0 if axis == "source" else 1
    out = Counter()
    for source, published, count in notes:
        key = (source, published)[index]
        out[key] += count
    return out[0], out[1]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--report", action="store_true", required=True)
    p.parse_args()
    initial = {1,2}
    planned = set(range(3,15))
    filtered = {13,14}
    admitted = planned-filtered
    positions = [
        {1,2,5,6,8,9},
        {3,4},
        {7},
        {10,11,12},
    ]
    observed = (1,2,5,5,6,8,9,9)
    check(set(observed) == positions[0] and len(observed)-len(positions[0]) == 2, "replica case")
    check(set.union(*positions) == initial|admitted and sum(map(len,positions)) == 12, "base conservation")
    check(tuple(map(len, positions)) == (6,2,1,3), "partition case")
    check(tuple(len(admitted & group) for group in positions) == (4,2,1,3), "cohort case")
    logs = [(0,1,2), (0,0,1)]
    check(hist(logs, "source") == (3,0) and hist(logs, "observed") == (1,2), "delayed diagnostic")
    reassigned = [{item} for item in (3,4,7)]
    check(len({(frozenset({3,4,7}-x),frozenset(x)) for x in reassigned}) == 3, "nonidentifiability")
    check(counter_delta(("a",7),("a",7)) == 0, "known zero")
    check(counter_delta(("a",7),None) is None and counter_delta(("a",7),("b",0)) is None, "unknown")
    grid = 0
    for records in product(range(4),repeat=4):
        ordered = Counter(records)
        reference = [{i for i, bag in enumerate(records) if bag == n} for n in range(4)]
        check(set.union(*reference) == set(range(4)), "grid coverage")
        check(all(not (u & v) for i,u in enumerate(reference) for v in reference[i+1:]), "grid overlap")
        check(tuple(ordered[i] for i in range(4)) == tuple(map(len,reference)), "grid mismatch")
        grid += 1
    check(grid == 256, "wrong grid size")
    print(f"contract=LO087-v1 start=2 planned=12 filtered=2 admitted=10 unique=6 observed=8 "
          f"buffer_loss=2 writer_loss=1 pending=3 source=3/0 notice=1/2 worlds=3 grid={grid}")


if __name__ == "__main__":
    main()

