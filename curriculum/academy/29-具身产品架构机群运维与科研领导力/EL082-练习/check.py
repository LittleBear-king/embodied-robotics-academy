from fractions import Fraction as F

ROWS = {
    "reed": (6, 4), "fern": (8, 6), "moss": (10, 8)
}
SUITE = frozenset(ROWS)

def witness(rows, *, rule="v1", metric="marks", target=F(1, 4)):
    if rule != "v1" or metric != "marks":
        return "out-of-scope", None
    if set(rows) != SUITE or any(a <= 0 or b < 0 for a, b in rows.values()):
        return "unresolved", None
    a = sum(x for x, _ in rows.values())
    b = sum(y for _, y in rows.values())
    gain = F(a-b, a)
    return ("met" if gain >= target else "missed"), (a, b, gain)

cases = [
    (ROWS, {}, ("met", (24, 18, F(1, 4)))),
    (ROWS, {"target": F(3, 10)}, ("missed", (24, 18, F(1, 4)))),
    (dict(ROWS, reed=(6, 5)), {}, ("missed", (24, 19, F(5, 24)))),
    (dict(ROWS, reed=(6, 7), fern=(8, 3)), {}, ("met", (24, 18, F(1, 4)))),
    (ROWS, {"rule": "v2"}, ("out-of-scope", None)),
    (ROWS, {"metric": "seconds"}, ("out-of-scope", None)),
    ({"reed": ROWS["reed"], "fern": ROWS["fern"]}, {}, ("unresolved", None)),
    (dict(ROWS, reed=(0, 0)), {}, ("unresolved", None)),
]
for i, (data, args, expected) in enumerate(cases, 1):
    actual = witness(data, **args)
    if actual != expected:
        raise RuntimeError((i, actual, expected))
    print(i, actual)
if not any(new > old for old, new in cases[3][0].values()):
    raise RuntimeError("negative control must hide an individual regression")
print("same aggregate, individual regression present")
