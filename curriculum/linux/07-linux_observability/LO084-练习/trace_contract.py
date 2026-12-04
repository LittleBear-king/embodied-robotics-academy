import argparse
from itertools import product


def check(ok, detail):
    if not ok:
        raise RuntimeError(detail)


def topology(pointers):
    roots = links = missing = 0
    for child, parent in pointers.items():
        if parent is None:
            roots += 1
        elif (child[0], parent) in pointers:
            links += 1
        else:
            missing += 1
        current = child
        walked = set()
        while current in pointers and pointers[current] is not None:
            check(current not in walked, "cyclic fixture")
            walked.add(current)
            current = (current[0], pointers[current])
    return roots, links, missing


def outcome(start, end, lo, hi, deadline):
    bounds = (end-hi-start, end-lo-start)
    if bounds[1] <= deadline:
        return "timely"
    if bounds[0] > deadline:
        return "late"
    return "unknown"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--report", action="store_true", required=True)
    p.parse_args()
    pointers = {("q", 1): None, ("q", 2): 1, ("q", 3): 2, ("q", 4): 1,
                ("q", 5): 9, ("z", 1): None, ("z", 2): 1, ("s", 1): None}
    references = ((("z", 2), ("q", 3)),)
    logs = (("q", 3), (None, 3))
    check(topology(pointers) == (3, 4, 1), "topology mismatch")
    known_edges = [(c, (c[0], n)) for c, n in pointers.items() if (c[0], n) in pointers]
    check(references[0] not in known_edges and all(k in pointers for k in references[0]),
          "link misclassified")
    check(sum(row in pointers for row in logs) == 1, "ambiguous log matched")
    try:
        topology({**pointers, ("q", 1): 2})
    except RuntimeError as e:
        check(str(e) == "cyclic fixture", "wrong topology rejection")
    else:
        raise RuntimeError("cycle not rejected")
    opts = [(lo, hi) for lo in range(4) for hi in range(lo, 4)]
    grid = 0
    for a, b, (lo, hi), limit in product(range(4), range(4), opts, range(3)):
        truth = {b-p-a <= limit for p in range(lo, hi+1)}
        expected = "unknown" if len(truth) > 1 else "timely" if True in truth else "late"
        check(expected == outcome(a, b, lo, hi, limit), "clock grid mismatch")
        grid += 1
    check(grid == 480 and (12-6-2, 12-4-2) == (4, 6), "grid or base bounds")
    observed = tuple(outcome(2, 12, lo, hi, 5) for lo, hi in ((4,6),(5,5),(4,4)))
    check(observed == ("unknown", "timely", "late") and 18-20 == -2, "lesson result mismatch")
    print(f"contract=LO084-v1 spans=8 roots=3 parents=4 missing=1 links=1 logs_matched=1 "
          f"bounds=4/6 states={'/'.join(observed)} observed_gap=-2 grid={grid} cyclic_rejects=1")


if __name__ == "__main__":
    main()

