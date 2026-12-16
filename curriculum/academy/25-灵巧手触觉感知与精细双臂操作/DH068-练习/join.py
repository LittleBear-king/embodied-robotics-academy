"""Off-line causal evidence join for paper envelopes, not a controller."""
from dataclasses import dataclass, replace
from itertools import permutations, product

ROLES = ("survey", "accept", "review")
SOURCE = dict(zip(ROLES, ("desk-left", "desk-right", "desk-review")))

@dataclass(frozen=True, order=True)
class Key:
    item: str
    round: int
    phase: str
    revision: str

@dataclass(frozen=True, order=True)
class Evidence:
    key: Key
    role: str
    source: str
    token: str
    parents: tuple[str, ...] = ()

def assess(rows, target):
    """Return (verdict, role/tokens); exact duplicates are idempotent."""
    a = {r for r in rows if r.key == target}
    valid = {r for r in a if r.role in SOURCE and r.source == SOURCE[r.role]}
    selected = tuple(tuple(sorted(r for r in valid if r.role == role)) for role in ROLES)
    witness = tuple((role, tuple(r.token for r in rs)) for role, rs in zip(ROLES, selected))
    if any(len(x) > 1 for x in selected) or len({r.token for r in valid}) != len(valid):
        return "conflict", witness
    if any(not x for x in selected):
        return "missing", witness
    (s,), (a,), (r,) = selected
    if s.parents or a.parents != (s.token,) or r.parents != (s.token, a.token):
        return "lineage", witness
    return "ready", witness

def scalar_oracle(rows, target):
    """Independent existence search over role-specific candidate products."""
    raw = list(dict.fromkeys(r for r in rows
                            if r.key == target and SOURCE.get(r.role) == r.source))
    # Under the exercise contract a conflict blocks the complete target group.
    for i, x in enumerate(raw):
        for y in raw[i+1:]:
            if x.role == y.role or x.token == y.token:
                return "conflict"
    choices = [[r for r in raw if r.role == role] for role in ROLES]
    if not all(choices):
        return "missing"
    for s, a, r in product(*choices):
        if not s.parents and a.parents == (s.token,) and r.parents == (s.token, a.token):
            return "ready"
    return "lineage"

def require(ok, label):
    if not ok:
        raise RuntimeError(label)

def main():
    k = Key("paper-A", 4, "dual", "v2")
    old = replace(k, round=3)
    s = Evidence(k, "survey", "desk-left", "s4")
    a = Evidence(k, "accept", "desk-right", "a4", ("s4",))
    r = Evidence(k, "review", "desk-review", "r4", ("s4","a4"))
    ao = replace(a, key=old, token="a3")
    rv = replace(r, key=replace(k, revision="v1"))
    cases = [
        ("complete", (s,a,r), "ready"),
        ("old-round", (s,ao,r), "missing"),
        ("old-revision", (s,a,rv), "missing"),
        ("wrong-source", (s,replace(a,source="desk-left"),r), "missing"),
        ("parent-mismatch", (s,a,replace(r,parents=("s4","a3"))), "lineage"),
        ("root-has-parent", (replace(s,parents=("prior",)),a,r), "lineage"),
        ("role-conflict", (s,a,r,replace(a,token="second")), "conflict"),
        ("token-conflict", (s,replace(a,token="s4"),r), "conflict"),
        ("exact-retransmit", (s,a,r,a), "ready"),
        ("foreign-noise", (s,a,r,ao,rv), "ready"),
    ]
    evaluated=0
    for label, rows, expect in cases:
        initial = assess(rows,k)
        require(initial[0] == expect,label)
        for ordered in permutations(rows):
            require(assess(ordered,k)==initial,label+" order")
            require(scalar_oracle(ordered,k)==expect,label+" oracle")
            evaluated+=1
    print(f"{len(cases)} synthetic cases; {evaluated} reorderings; no hardware or network")

if __name__=="__main__":
    main()
