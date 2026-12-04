"""Two entirely fictional observers and finite classroom ledgers."""
import argparse
import json
from itertools import product

CELLS = {
    "steady": (100, 103, 104, 111),
    "burst": (200, 206, 209, 224),
}


def contrasts(c):
    t00, t10, t01, t11 = c
    if min(c) <= 0:
        raise ValueError("invalid wall times")
    return {"A_when_B_off": t10-t00, "A_when_B_on": t11-t01,
            "B_when_A_off": t01-t00, "B_when_A_on": t11-t10,
            "AB_over_base": t11-t00, "interaction": t11-t10-t01+t00,
            "additive_wall": t10+t01-t00}


def paper_queue(batches, capacity):
    if capacity < 1:
        raise ValueError("invalid paper capacity")
    admitted, denied = [], []
    seen = set()
    for batch in batches:
        free = capacity
        for identity in batch:
            if identity in seen:
                raise ValueError("duplicate paper ID")
            seen.add(identity)
            if free:
                admitted.append(identity)
                free -= 1
            else:
                denied.append(identity)
    return {"admitted": admitted, "denied": denied,
            "planned": len(seen), "capacity": capacity}


def require(ok, label):
    if not ok:
        raise SystemExit(label)


def report():
    matrices = {name: contrasts(c) for name, c in CELLS.items()}
    require([v["interaction"] for v in matrices.values()] == [4, 9], "interaction")
    require([v["additive_wall"] for v in matrices.values()] == [107, 215], "additivity")
    require([v["AB_over_base"] for v in matrices.values()] == [11, 24], "combined")
    a, b = ("A1", "A2"), ("B1", "B2")
    queues = {"A_only": paper_queue((a,), 3), "B_only": paper_queue((b,), 3),
              "A_first": paper_queue((a+b,), 3), "B_first": paper_queue((b+a,), 3),
              "separate_batches": paper_queue((a,b), 3)}
    require([queues[k]["denied"] for k in ("A_only","B_only","A_first","B_first","separate_batches")]
            == [[], [], ["B2"], ["A2"], []], "queue witnesses")
    require(all(v["planned"] == len(v["admitted"])+len(v["denied"])
                for v in queues.values()), "queue mass")
    try:
        paper_queue((("A1","A1"),), 3)
    except ValueError:
        pass
    else:
        raise SystemExit("duplicate was accepted")
    grid = 0
    for base, a_inc, b_inc, cross in product(range(10, 13), range(3), range(3), range(-2, 3)):
        cells = (base, base+a_inc, base+b_inc, base+a_inc+b_inc+cross)
        v = contrasts(cells)
        independent = (cells[3]-cells[2])-(cells[1]-cells[0])
        require(v["interaction"] == independent == cross, "four-cell grid")
        grid += 1
    require(grid == 135, "grid size")
    return {"matrices": matrices, "queues": queues, "grid": grid, "groups": 7}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true")
    if not parser.parse_args().report:
        parser.error("--report is required")
    print(json.dumps(report(), sort_keys=True, separators=(",", ":")))
