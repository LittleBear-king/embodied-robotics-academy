"""Pure arithmetic for three fictional classroom booth tasks."""
from itertools import permutations

TASK = {"A": (3, 3, 9), "B": (1, 4, 4), "C": (1, 10, 2)}
ORDERS = tuple(permutations(TASK))

def metrics(order):
    elapsed = 0
    lateness = []
    finish = []
    ontime = 0
    worth = 0
    for key in order:
        duration, deadline, value = TASK[key]
        elapsed += duration
        finish.append(elapsed)
        lateness.append(elapsed - deadline)
        if elapsed <= deadline:
            ontime += 1
            worth += value
    return (sum(finish), max(lateness), ontime, worth)

def check(name, got, expected):
    if got != expected:
        raise AssertionError(f"{name}: {got!r} != {expected!r}")
    print(f"{name}: {got}")

check("six orders", len(ORDERS), 6)
check("deadline order", metrics("ABC"), (12, 0, 3, 15))
check("shortest first", metrics("BCA"), (8, 2, 2, 6))
check("swap short tasks ties on these four metrics", metrics("CBA"), (8, 2, 2, 6))
check("shortest first minimizes sum", min(metrics(x)[0] for x in ORDERS), 8)
check("deadline order minimizes worst lateness", min(metrics(x)[1] for x in ORDERS), 0)
check("best timely score", max(metrics(x)[3] for x in ORDERS), 15)
check("only deadline order passes all deadlines",
      ["".join(x) for x in ORDERS if metrics(x)[2] == 3], ["ABC"])
feasible = [x for x in ORDERS if x.index("C") < x.index("A")]
check("prerequisite shrinks domain", len(feasible), 3)
check("hard deadlines infeasible with prerequisite", [x for x in feasible if metrics(x)[2] == 3], [])
check("doing marked task earlier is not full feasibility",
      ("C", "A", "B") in feasible and metrics("CAB")[2] < 3, True)
