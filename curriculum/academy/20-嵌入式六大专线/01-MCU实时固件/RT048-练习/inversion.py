"""Only paper CPU slots, no OS scheduling, system locks, devices or network."""
from itertools import product
import sys


def simulate(cost_l, release_h, release_m, cost_m, cost_h, inherit, shared=True):
    if not (0 < release_h < cost_l and release_h < release_m
            and min(cost_m, cost_h) > 0):
        raise ValueError("outside paper model")
    left = {"L": cost_l, "M": cost_m, "H": cost_h}
    introduced = {"L": 0, "M": release_m, "H": release_h}
    finish = {}
    trace = []
    blocked = 0
    while len(finish) < len(left):
        t = len(trace)
        held = shared and left["L"] > 0
        waiting = held and t >= release_h and left["H"] > 0
        blocked += int(waiting)
        priority = {"L": 4 if waiting and inherit else 1, "M": 2, "H": 3}
        ready = [job for job in left if left[job] and t >= introduced[job]
                 and not (job == "H" and waiting)]
        chosen = max(ready, key=priority.get) if ready else "."
        trace.append(chosen)
        if chosen != ".":
            left[chosen] -= 1
            if left[chosen] == 0:
                finish[chosen] = t + 1
    return "".join(trace), blocked, finish["H"]


def independent(l, h, m, c, w, inherit):
    # H is blocked at release; even before M arrives L has executed m slots or finished.
    middle_overlap = not inherit and m < l
    unlocked = l + (c if middle_overlap else 0)
    return unlocked - h, unlocked + w


def check(got, expected):
    if got != expected:
        raise AssertionError((got, expected))


def main():
    base = (4, 1, 2, 3, 1)
    check(simulate(*base, False), ("LLMMMLLH", 6, 8))
    check(simulate(*base, True), ("LLLLHMMM", 3, 5))
    check(simulate(*base, False, False), ("LHMMMLLL", 0, 2))
    check(simulate(4, 1, 4, 3, 1, False), ("LLLLHMMM", 3, 5))
    count = 0
    for l,h,m,c,w,mode in product(range(2,10), range(1,9), range(2,13),
                                   range(1,5), range(1,4), (False,True)):
        if h < min(l,m):
            res = simulate(l,h,m,c,w,mode)
            check(res[1:], independent(l,h,m,c,w,mode))
            count += 1
    print(f"3/3 groups; {count} independent comparisons")
    if "report" in sys.argv:
        for mode in False,True:
            trace, block, end = simulate(*base, mode)
            print(mode, trace, block, end, "pass" if end <= 6 else "late")


if __name__ == "__main__":
    main()
