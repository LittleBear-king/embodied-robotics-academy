"""Compare offline toy allocation schedules, not robot commands."""
from fractions import Fraction as F
import numpy as np

TASK = (6, 6, 4)
CAP = 10
ALLOWED = ((True, True, True), (True, True, False), (False, False, True))
CASES = {
    "simultaneous": ((6, 6, 4), (0, 0, 0), (0, 0, 0)),
    "phased": ((6, 0, 4), (0, 6, 0), (0, 0, 0)),
    "scaled": ((F(15, 4), F(15, 4), F(5, 2)), (0, 0, 0), (0, 0, 0)),
    "power_only_trap": ((6, 0, 0), (0, 6, 4), (0, 0, 0)),
    "phase_slower": ((3, 0, 2), (3, 6, 0), (0, 0, 2)),
}
EXPECTED = {
    "simultaneous": (F(16), (0,), (), (F(6), F(6), F(4)), 1),
    "phased": (F(10), (), (), (F(6), F(6), F(4)), 2),
    "scaled": (F(10), (), (), (F(15, 4), F(15, 4), F(5, 2)), 1),
    "power_only_trap": (F(10), (), ((1, 2),), (F(6), F(6), F(4)), 2),
    "phase_slower": (F(9), (), (), (F(6), F(6), F(4)), 3),
}

def check(cond, label):
    if not cond:
        raise RuntimeError(label)

def reference(rows):
    totals = [sum(map(F, row)) for row in rows]
    excess = tuple(i for i, total in enumerate(totals) if total > CAP)
    outside = tuple((i, j) for i, row in enumerate(rows) for j, value in enumerate(row)
                    if value > 0 and not ALLOWED[i][j])
    delivered = tuple(sum(F(row[j]) for row in rows) for j in range(len(TASK)))
    duration = max(i+1 for i, t in enumerate(totals) if t > 0)
    return max(totals), excess, outside, delivered, duration

def numeric(rows):
    matrix = np.asarray(rows, dtype=float)
    loads = np.sum(matrix, axis=1)
    forbidden = np.argwhere((matrix > 0) & ~np.asarray(ALLOWED))
    axis_work = np.sum(matrix, axis=0)
    return (float(max(loads)), tuple(np.flatnonzero(loads > CAP)),
            tuple(tuple(map(int, pair)) for pair in forbidden), tuple(map(float, axis_work)),
            int(np.flatnonzero(loads > 0)[-1])+1)

def main():
    for name, rows in CASES.items():
        ref = reference(rows)
        numeric_result = numeric(rows)
        check(numeric_result == ref == EXPECTED[name], name)
        peak, over, outside, work, duration = ref
        complete = tuple(map(F, TASK)) == work
        print(f"{name}: peak={peak}, cap_breach={over}, support_breach={outside}, "
              f"work={','.join(map(str,work))}, finish_bin={duration}, full_target={str(complete).lower()}")
    print("checks=peak,masked_conflict,work_dose,finish_time,scaling_not_completion")

if __name__ == "__main__":
    main()
