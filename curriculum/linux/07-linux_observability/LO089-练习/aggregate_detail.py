import argparse
from itertools import product


def check(ok, why):
    if not ok:
        raise RuntimeError(why)


def aggregate(samples):
    return (len(samples), sum(samples), sum(v > 5 for v in samples),
            tuple(sum(v <= bound for v in samples) for bound in (4, 7)) + (len(samples),))


def overlap(task, state):
    return max(0, min(task[1], state[1])-max(task[0], state[0]))


def paper_snapshot(when, event):
    start, end = event
    current = ((1 << 0) | (1 << 2)) if start <= when < end else 0
    history = ((1 << 16) | (1 << 18)) if when >= start else 0
    return current | history


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true", required=True)
    parser.parse_args()
    world1, world2 = (8,8,2,2), (2,2,8,8)
    check(aggregate(world1) == aggregate(world2) == (4,20,2,(2,2,4)), "aggregate mismatch")
    stages = [tuple(sum(x > 5 for x in world[i:i+2]) for i in (0,2)) for world in (world1,world2)]
    check(stages == [(2,0),(0,2)], "detail inversion mismatch")
    check(aggregate((8,10))[1] == aggregate((9,9))[1] and
          sum(x>9 for x in (8,10)) != sum(x>9 for x in (9,9)), "bucket interior mismatch")
    task = (340,390)
    events = [(350,380),(620,650)]
    snaps = [tuple(paper_snapshot(t, ev) for t in (0,1000)) for ev in events]
    check(snaps == [(0,0x50000)] * 2, "projection mismatch")
    check([overlap(task, ev) for ev in events] == [30,0], "hidden relationship mismatch")
    check(overlap(task,(390,420)) == 0, "adjacent not overlap")
    intervals = [(s,e) for s in range(6) for e in range(s+1,6)]
    grid = 0
    for a,b in product(intervals,repeat=2):
        ref = len(set(range(*a)) & set(range(*b)))
        check(ref == overlap(a,b), "independent intersection mismatch")
        grid += 1
    check(grid == 225, "coverage mismatch")
    print(f"contract=LO089-v1 count=4 sum=20 late=2 buckets=2/2/4 stage_worlds=2/0,0/2 "
          f"snapshots=0x0/0x50000,0x0/0x50000 hidden_overlap_ms=30/0 grid={grid}")


if __name__ == "__main__":
    main()

