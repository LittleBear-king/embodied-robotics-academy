TARGET = ("map-A", "paired-v2")
NEEDED = {"north", "south"}
N = ("north", TARGET, True, "yes")
S = ("south", TARGET, True, "yes")
NO = ("north", TARGET, True, "no")

def hearing(rows):
    yes, no = set(), set()
    for case, key, witnessed, outcome in rows:
        if key != TARGET or case not in NEEDED or not witnessed:
            continue
        if outcome == "yes":
            yes.add(case)
        if outcome == "no":
            no.add(case)
    if yes & no:
        return "conflict"
    if no:
        return "counterexample"
    if NEEDED <= yes:
        return "supported"
    return "pending"

cases = [
    ([], "pending"), ([N], "pending"), ([N, N], "pending"),
    ([N, ("south", ("map-B", "paired-v2"), True, "yes")], "pending"),
    ([N, ("south", TARGET, False, "yes")], "pending"),
    ([N, S], "supported"), ([S, N], "supported"),
    ([NO], "counterexample"), ([N, NO, S], "conflict"),
    ([S, NO, N], "conflict"),
    ([N, S, ("north", TARGET, False, "no")], "supported"),
]
for idx, (rows, expected) in enumerate(cases, 1):
    actual = hearing(rows)
    if actual != expected:
        raise RuntimeError((idx, actual, expected))
    print(idx, actual)
