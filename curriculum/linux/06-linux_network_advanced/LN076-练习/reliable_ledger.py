from itertools import permutations, product

IDS = ("first", "second")

def need(ok, why):
    if not ok:
        raise RuntimeError(why)

def event(kind, attempt="first", generation="paper"):
    return generation, attempt, kind

def audit(rows, now):
    report = {a: set() for a in IDS}
    bad = []
    tool = 0
    for i, (generation, attempt, kind) in enumerate(rows):
        if generation != "paper" or attempt not in report:
            bad.append(i)
            continue
        if kind == "T":
            tool += 1
            continue
        current = report[attempt]
        if (kind in current or (kind != "S" and "S" not in current)
                or (kind in "WEO" and current.intersection("EO"))):
            bad.append(i)
            continue
        current.add(kind)
    dispositions, evidence = {}, {}
    for a, facts in report.items():
        dispositions[a] = ("ERROR" if "E" in facts else "OK" if "O" in facts
                           else "MISSING" if "S" not in facts else "WAIT" if now < 5 else "UNPROVEN")
        facets = facts.intersection("PG")
        evidence[a] = ({frozenset(): "UNKNOWN", frozenset("P"): "PRE",
                        frozenset("G"): "PEER", frozenset("PG"): "CONFLICT"}[frozenset(facets)],
                       "W" in facts)
    return dispositions, evidence, tool, tuple(bad)

def oracle(seq):
    candidates = []
    for flags in product((False, True), repeat=len(seq)):
        index = {item: i for i, (item, yes) in enumerate(zip(seq, flags)) if yes}
        if any(k != "S" and index.get("S", 99) > i for k, i in index.items()):
            continue
        terminal = [i for k, i in index.items() if k in "EO"]
        if len(terminal) > 1 or terminal and index.get("W", -1) > terminal[0]:
            continue
        candidates.append(flags)
    flags = max(candidates)
    kept = {k for k, yes in zip(seq, flags) if yes}
    state = next((v for k, v in (("E", "ERROR"), ("O", "OK"), ("S", "UNPROVEN"))
                  if k in kept), "MISSING")
    kind = ("CONFLICT" if {"P", "G"} <= kept else "PRE" if "P" in kept
            else "PEER" if "G" in kept else "UNKNOWN")
    return state, (kind, "W" in kept), tuple(i for i, yes in enumerate(flags) if not yes)

def main():
    base = [event(c) for c in "SWE"] + [event(c, "second") for c in "SO"]
    pre = audit(base + [event("P")], 5)
    peer = audit(base + [event("G")], 5)
    checks = (
        pre[0] == peer[0] == {"first": "ERROR", "second": "OK"},
        pre[1]["first"] == ("PRE", True) and peer[1]["first"] == ("PEER", True),
        audit(base, 5)[1]["first"] == ("UNKNOWN", True),
        audit(base + [event("P"), event("G")], 5)[1]["first"] == ("CONFLICT", True),
        audit([event("S"), event("W"), event("T")], 4) ==
        ({"first": "WAIT", "second": "MISSING"},
         {"first": ("UNKNOWN", True), "second": ("UNKNOWN", False)}, 1, ()),
        audit([event("S"), event("W")], 5)[0]["first"] == "UNPROVEN",
        audit([event("S"), event("W"), event("O")], 6)[0]["first"] == "OK",
        audit([event("E"), event("S")], 5)[-1] == (0,),
        audit(base + [event("P", generation="old")], 5)[-1] == (5,),
        audit(base + [event("O")], 5)[-1] == (5,),
        audit(base + [event("G", "second")], 5)[1]["first"] == ("UNKNOWN", True),
        audit([event(c) for c in "SEW"], 5)[1]["first"] == ("UNKNOWN", False),
    )
    need(all(checks), "fixed checks")
    n = 0
    for seq in permutations("SWEOPG"):
        states, why, _, bad = audit(map(event, seq), 5)
        need((states["first"], why["first"], bad) == oracle(seq), seq)
        n += 1
    print("same terminal pair ERROR/OK: PRE versus PEER evidence; without evidence UNKNOWN; both CONFLICT")
    print("observation failure/feedback gap not terminal; second attempt does not erase first")
    print(f"12 fixed checks; {n} independent ordering comparisons; synthetic only")

if __name__ == "__main__":
    main()
