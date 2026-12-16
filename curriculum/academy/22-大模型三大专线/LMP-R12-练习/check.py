from itertools import permutations

SCOPES = {"AX1", "AX2", "AY1", "BX1"}
SHEET = {"w01", "w02", "w03", "w04"}
parts = (
    frozenset({("AX1", "w01", "+"), ("AX2", "w03", "+")}),
    frozenset({("AX1", "w02", "-"), ("AY1", "w04", "-")}),
    frozenset({("AX1", "w01", "+")}),
)


def combine(left, right):
    joined = left | right
    slots = {}
    for scope, witness, sign in joined:
        if scope not in SCOPES or witness not in SHEET or sign not in {"+", "-"}:
            raise ValueError("contract")
        slot = scope, witness
        if slot in slots and slots[slot] != sign:
            raise ValueError("witness contradicts its own row")
        slots[slot] = sign
    return joined


def report(records, scope):
    left = sorted(w for k,w,p in records if k == scope and p == "+")
    right = sorted(w for k,w,p in records if k == scope and p == "-")
    state = { (False,False):"absent", (True,False):"supports",
              (False,True):"disputes", (True,True):"conflict" }[bool(left),bool(right)]
    return f"{scope} {state} support={','.join(left) or '-'} dispute={','.join(right) or '-'}"


def need(ok):
    if not ok:
        raise RuntimeError("check")


base = combine(combine(parts[0],parts[1]),parts[2])
need(combine(base,base) == base)
for a,b,c in permutations(parts):
    need(combine(combine(a,b),c) == combine(a,combine(b,c)) == base)
print("permutations-grouping-duplicates ok")
for k, expected in zip(sorted(SCOPES),("conflict","supports","disputes","absent")):
    r = report(base,k)
    need(r.split()[1] == expected)
    print(r)
for extra in [{("AX0","w03","+")}, {("AX1","w01","-")}, {("AX1","w00","+")}]:
    try:
        combine(base,extra)
    except ValueError:
        print("bad-witness-or-scope rejected")
    else:
        raise RuntimeError("mismatch accepted")
# Withdrawal is a new snapshot, never an append-only union.
new = frozenset(row for row in base if row[:2] != ("AX1","w02"))
need(combine(base,new) == base)
print("recomputed",report(new,"AX1"))
