"""Synthetic evidence labels only; no device, transport or packet format."""
from dataclasses import dataclass, replace
from itertools import product

@dataclass(frozen=True)
class Case:
    receipt: str = "ok"
    tagged: bool = True
    source: str = "independent"
    scope: str = "active"
    epoch: int = 2
    tick: int = 7
    value: int | None = 6

def evaluate(c):
    communication = c.receipt if c.tagged else "unbound"
    if c.source != "independent":
        return communication, "source"
    if c.scope != "active":
        return communication, "scope"
    if c.epoch != 2:
        return communication, "epoch"
    if not 5 <= c.tick < 9:
        return communication, "window"
    if c.value is None:
        return communication, "missing"
    return communication, "match" if c.value == 6 else "different"

b = Case()
fixed = (
    ("both", b, ("ok", "match")),
    ("no_receipt", replace(b, receipt="missing"), ("missing", "match")),
    ("receipt_only", replace(b, value=None), ("ok", "missing")),
    ("contradiction", replace(b, value=7), ("ok", "different")),
    ("unbound", replace(b, tagged=False), ("unbound", "match")),
    ("echo", replace(b, source="echo"), ("ok", "source")),
    ("staged", replace(b, scope="shadow"), ("ok", "scope")),
    ("old", replace(b, epoch=1), ("ok", "epoch")),
    ("early", replace(b, tick=4), ("ok", "window")),
    ("lower", replace(b, tick=5), ("ok", "match")),
    ("upper", replace(b, tick=9), ("ok", "window")),
    ("negative_receipt", replace(b, receipt="denied"), ("denied", "match")),
)
def check(got, expected):
    if got != expected:
        raise AssertionError((got, expected))

for name, c, expected in fixed:
    check(evaluate(c), expected)
    print(name, *expected)

count = 0
for fields in product(("ok", "missing", "denied"), (False, True),
                      ("echo", "independent"), ("shadow", "active"),
                      (1, 2), range(4, 11), (None, 5, 6, 7)):
    c = Case(*fields)
    failures = [
        name for name, acceptable in zip(
            ("source", "scope", "epoch", "window", "missing"),
            ({"independent"}, {"active"}, {2}, {5, 6, 7, 8}, {5, 6, 7}))
        if getattr(c, {"window": "tick", "missing": "value"}.get(name, name))
        not in acceptable
    ]
    outcome = (failures or [{5: "different", 6: "match", 7: "different"}.get(c.value)])[0]
    check(evaluate(c), ({True: c.receipt, False: "unbound"}[c.tagged], outcome))
    count += 1
print(f"PASS {len(fixed)} fixed, {count} independent")
