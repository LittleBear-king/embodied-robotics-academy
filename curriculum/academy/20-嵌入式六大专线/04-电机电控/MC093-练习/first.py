"""Paper permission tokens. No control output or external inputs."""
from itertools import product

ITEMS = ("identity", "config", "observation", "permission")

def decide(epoch, rows, revoked):
    if revoked:
        return "BLOCK", ("revoked",)
    ledger = dict(rows)
    if len(ledger) != len(rows) or set(ledger) - set(ITEMS):
        return "BLOCK", ("invalid",)
    no = tuple(k for k in ITEMS if ledger.get(k) == (epoch, "no"))
    missing = tuple(k for k in ITEMS if ledger.get(k) != (epoch, "yes"))
    if no:
        return "BLOCK", no
    if missing:
        return "WAIT", missing
    return "PAPER_ELIGIBLE", ()

base = tuple((k, (2, "yes")) for k in ITEMS)
fixed = (
    ("empty", (), False, ("WAIT", ITEMS)),
    ("ready", base, False, ("PAPER_ELIGIBLE", ())),
    ("late_revoke", base, True, ("BLOCK", ("revoked",))),
    ("old", base[:-1] + (("permission", (1, "yes")),), False, ("WAIT", ("permission",))),
    ("negative", base[:2] + (("observation", (2, "no")),), False, ("BLOCK", ("observation",))),
    ("duplicate", base + base[:1], False, ("BLOCK", ("invalid",))),
    ("unexpected", base + (("extra", (2, "yes")),), False, ("BLOCK", ("invalid",))),
)
def check(actual, expected):
    if actual != expected:
        raise AssertionError((actual, expected))

for name, rows, revoke, expected in fixed:
    check(decide(2, rows, revoke), expected)
    print(name, *expected)
count = 0
for states in product(("absent", "old", "no", "yes"), repeat=4):
    for revoked in (False, True):
        data = {"old": (1, "yes"), "no": (2, "no"), "yes": (2, "yes")}
        rows = tuple((k, data[s]) for k, s in zip(ITEMS, states) if s != "absent")
        codes = {"absent": 1, "old": 1, "no": 2, "yes": 0}
        worst = max(map(codes.get, states))
        cause = tuple(ITEMS[i] for i in range(4) if codes[states[i]] == worst and worst)
        expected = ("BLOCK", ("revoked",)) if revoked else (
            ("PAPER_ELIGIBLE", "WAIT", "BLOCK")[worst], cause)
        check(decide(2, rows[::-1], revoked), expected)
        count += 1
print(f"PASS {len(fixed)} fixed, {count} independent")
