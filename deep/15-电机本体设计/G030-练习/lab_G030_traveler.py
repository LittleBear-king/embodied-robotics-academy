"""Synthetic document checker: imaginary phase slots and logical ledger only."""
import cmath
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from math import tau

PHASES = "ABC"
ROLES = ("ROOT", "NODE", "EXIT")
RING = 12


@dataclass(frozen=True)
class Entry:
    asset: str
    phase: str
    logical_role: str
    tick_p: int
    tick_n: int
    tokens: int
    segment_type: str
    src: str
    dst: str


def card():
    return tuple(Entry(f"example-{phase}-{k}", phase, name, (j*4+k) % RING,
                       (j*4+k+6) % RING, 4+k, typ,
                       f"{phase}:{src}", f"{phase}:{dst}")
                 for j, phase in enumerate(PHASES)
                 for k, (name, typ, src, dst) in enumerate((
                     ("FIRST", "x", "ROOT", "NODE"),
                     ("SECOND", "y", "NODE", "EXIT"))))


def check(entries):
    groups = defaultdict(list)
    ids = set()
    for e in entries:
        if (e.phase not in tuple(PHASES) or e.asset in ids or
            e.logical_role not in ("FIRST", "SECOND") or
            e.segment_type not in ("x", "y") or type(e.tokens) is not int or e.tokens <= 0 or
            any(type(k) is not int or not 0 <= k < RING for k in (e.tick_p,e.tick_n)) or
            e.tick_p == e.tick_n):
            raise ValueError("entry invalid or duplicate")
        ids.add(e.asset)
        groups[e.phase].append(e)
    if any(not groups[p] for p in PHASES):
        raise ValueError("a phase record is missing")

    inventories = [Counter((e.tokens, e.segment_type, e.logical_role)
                           for e in groups[p]) for p in PHASES]
    inventory_ok = all(a == inventories[0] for a in inventories)
    pos = lambda k: cmath.exp(1j*tau*k/RING)
    # No winding factors or physical values inferred from these drawings.
    z = [sum(e.tokens*(pos(e.tick_p)-pos(e.tick_n)) for e in groups[p])
         for p in PHASES]
    normalized = [a*pos(-j*4) for j, a in enumerate(z)]
    rotation_ok = all(abs(a-normalized[0]) < 1e-8 for a in normalized)
    rotation_ok &= all(abs(a) > 1e-8 for a in z)

    expected = Counter({("FIRST", "ROOT", "NODE"): 1,
                        ("SECOND", "NODE", "EXIT"): 1})
    net_ok = True
    for p in PHASES:
        g = groups[p]
        if any(e.src not in {p+":"+r for r in ROLES} or e.dst not in {p+":"+r for r in ROLES} for e in g):
            net_ok = False
        edges = Counter((e.logical_role, e.src.split(":")[-1], e.dst.split(":")[-1])
                        for e in g)
        net_ok &= edges == expected and all(a in ROLES and b in ROLES for _, a,b in edges)
    return inventory_ok, rotation_ok, net_ok


def anchor(entries):
    """Independent witness separate from the three relative checks."""
    return any(e.asset == "example-A-0" and e.phase == "A" and
               e.tick_p == 0 and e.tick_n == 6 for e in entries)


def mutate(entries, i, **changes):
    return tuple(replace(e, **changes) if j == i else e for j,e in enumerate(entries))


def verify():
    a = card()
    wrong_weight = mutate(a, 2, tokens=3)
    polarity = mutate(a, 2, tick_p=10, tick_n=4)
    wrong_segment = mutate(a, 2, segment_type="y")
    wrong_route = mutate(a, 3, dst="C:EXIT")
    global_shift = tuple(replace(e, tick_p=(e.tick_p+1)%RING, tick_n=(e.tick_n+1)%RING) for e in a)
    global_flip = tuple(replace(e, tick_p=e.tick_n, tick_n=e.tick_p) for e in a)
    assert check(a) == check(reversed(a)) == (True, True, True) and anchor(a)
    assert check(wrong_weight) == (False, False, True)
    assert check(wrong_segment) == (False, True, True)
    assert check(polarity) == (True, False, True)
    assert check(wrong_route) == (True, True, False)
    assert check(global_shift) == check(global_flip) == (True, True, True)
    assert not anchor(global_shift) and not anchor(global_flip)
    for case in (a+a[:1], tuple(e for e in a if e.phase != "C"), mutate(a,0,tokens=True)):
        try:
            check(case)
        except ValueError:
            pass
        else:
            raise AssertionError("malformed card not rejected")
    return {"base": a, "wrong weight": wrong_weight, "wrong segment": wrong_segment,
            "one sign swap": polarity, "cross-phase edge": wrong_route,
            "global shift": global_shift, "global flip": global_flip}


if __name__ == "__main__":
    cases = verify()
    print("PASS: three relative checks, independent reference, and malformed-input guards")
    print("columns: inventory / rotated vector / route graph / independent anchor")
    for title, entries in cases.items():
        print(title, *check(entries), anchor(entries))
    print("INERT DOCUMENT ONLY: no product wiring, equipment or compliance claims.")
