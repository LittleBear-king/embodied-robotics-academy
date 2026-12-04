from itertools import permutations, product

GEN = "paper-two"
PLAN = ("A", "B")

def need(ok, why):
    if not ok:
        raise RuntimeError(why)

def row(job, action, n=None, generation=GEN):
    return generation, job, action, n

def audit(rows, tick):
    submitted, terminal, adopted, rejected = set(), {}, set(), []
    for i, (generation, job, action, n) in enumerate(rows):
        if generation != GEN or job not in PLAN:
            rejected.append((i, "IDENTITY"))
        elif action == "S" and job not in submitted:
            submitted.add(job)
        elif action in ("C", "E") and job in submitted and job not in terminal:
            if action == "C" and (type(n) is not int or n < 0):
                rejected.append((i, "FIELD"))
            else:
                terminal[job] = (action, n if action == "C" else None)
        elif action == "U" and terminal.get(job, ("?", None))[0] == "C" and job not in adopted:
            adopted.add(job)
        else:
            rejected.append((i, "ORDER"))
    return (
        {j: terminal[j][0] if j in terminal else
         ("MISSING" if j not in submitted else "WAIT" if tick < 5 else "UNPROVEN")
         for j in PLAN},
        frozenset(adopted),
        sum(n for status, n in terminal.values() if status == "C"),
        tuple(rejected),
    )

def oracle(seq):
    choices = []
    for mask in product((False, True), repeat=len(seq)):
        index = {(j, k): i for i, ((_, j, k, _), include) in enumerate(zip(seq, mask)) if include}
        if any((j, k) in index and not index.get((j, d), 99) < index[j, k]
               for j in PLAN for d, k in (("S", "C"), ("C", "U"))):
            continue
        choices.append(mask)
    flags = max(choices)
    allowed = [r for r, f in zip(seq, flags) if f]
    sets = {k: {j for _, j, action, _ in allowed if action == k} for k in "SCU"}
    return ({j: "C" if j in sets["C"] else "WAIT" if j in sets["S"] else "MISSING"
             for j in PLAN},
            frozenset(sets["U"]),
            sum(n for _, _, action, n in allowed if action == "C"),
            tuple((i, "ORDER") for i, accepted in enumerate(flags) if not accepted))

def main():
    sa, sb, ca, cb, ua, ub = (row(j, k, length) for j, k, length in (
        ("A", "S", None), ("B", "S", None), ("A", "C", 5),
        ("B", "C", 7), ("A", "U", None), ("B", "U", None),
    ))
    good = audit((sa, sb, cb, ub, ca), 4)
    bad = audit((sa, sb, ub, cb, ca), 4)
    checks = (
        good == ({"A": "C", "B": "C"}, frozenset("B"), 12, ()),
        bad == (good[0], frozenset(), 12, ((2, "ORDER"),)),
        audit((sa, sb, ub, cb, ca, ub), 4) ==
        (good[0], good[1], 12, ((2, "ORDER"),)),
        audit((sa, sb, row("A", "E", 99), ua, cb), 4) ==
        ({"A": "E", "B": "C"}, frozenset(), 7, ((3, "ORDER"),)),
        audit((sa, ca, row("A", "E", 99)), 4) ==
        ({"A": "C", "B": "MISSING"}, frozenset(), 5, ((2, "ORDER"),)),
        audit((sa, row("A", "C", 5, "paper-one")), 5) ==
        ({"A": "UNPROVEN", "B": "MISSING"}, frozenset(), 0, ((1, "IDENTITY"),)),
        audit((sa, row("A", "C", -1), ca), 4)[-1] == ((1, "FIELD"),),
        audit((ca, sa), 4)[0]["A"] == "WAIT",
        audit((sa,), 4)[0]["A"] == "WAIT" and audit((sa,), 5)[0]["A"] == "UNPROVEN",
        audit((sa, ca), 6)[0]["A"] == "C" and audit((sa,), 5)[0]["A"] == "UNPROVEN",
        audit((sa, row("A", "C", 0)), 4) ==
        ({"A": "C", "B": "MISSING"}, frozenset(), 0, ()),
    )
    need(all(checks), "fixed contrasts")
    count = 0
    for seq in permutations((sa, sb, ca, cb, ua, ub)):
        need(audit(seq, 4) == oracle(seq), seq)
        count += 1
    print("same 2 transport successes and 12 units: adoption 1/0; early adoption stays rejected")
    print("error field 99 excluded; deadline unproven is not error; late success does not backfill")
    print(f"11 fixed checks; {count} independent order comparisons; synthetic only")

if __name__ == "__main__":
    main()
