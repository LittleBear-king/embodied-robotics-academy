from itertools import permutations, product

GEN = "paper"
START = {"A": 0, "B": 1}
PRE = {"S": None, "T": "S", "I": "S", "R": "S", "V": "R", "U": "V"}

def need(ok, detail):
    if not ok:
        raise RuntimeError(detail)

def evidence(kind, tick, job="A", gen=GEN):
    return gen, job, tick, kind

def audit(rows, asof):
    observed = {j: {} for j in START}
    rejected = []
    for idx, (gen, job, tick, kind) in enumerate(rows):
        if tick > asof:
            continue
        if gen != GEN or job not in START:
            rejected.append(idx)
            continue
        stage = observed[job]
        prior = PRE[kind]
        if tick < START[job] or kind in stage or prior is not None and (
            prior not in stage or tick < stage[prior]
        ):
            rejected.append(idx)
            continue
        stage[kind] = tick
    return observed, tuple(rejected)

def outcomes(state, asof):
    res = {}
    for i, plan in START.items():
        ev = state[i]
        if "U" in ev:
            age = ev["U"] - plan
            res[i] = ("ON-TIME" if age <= 4 else "LATE", age)
        else:
            res[i] = ("UNPROVEN" if asof >= plan + 4 else "PENDING", None)
    return res

def oracle(seq):
    possible = []
    for flags in product((False, True), repeat=len(seq)):
        where = {k: i for i, (k, yes) in enumerate(zip(seq, flags)) if yes}
        if all(b not in where or where.get(a, 99) < where[b]
               for a, b in ("ST", "SI", "SR", "RV", "VU")):
            possible.append(flags)
    keep = max(possible)
    return ({k: i for i, (k, yes) in enumerate(zip(seq, keep)) if yes},
            tuple(i for i, yes in enumerate(keep) if not yes))

def main():
    base = [evidence("S", 1), evidence("R", 3), evidence("T", 3)]
    weak, _ = audit(base, 4)
    strong, _ = audit(base + [evidence("V", 4), evidence("U", 4)], 4)
    early = base + [evidence("U", 4), evidence("V", 4)]
    repaired = early + [evidence("U", 6)]
    checks = (
        weak["A"] == {"S": 1, "R": 3, "T": 3},
        outcomes(weak, 4)["A"] == ("UNPROVEN", None),
        outcomes(strong, 4)["A"] == ("ON-TIME", 4),
        audit(early, 4)[1] == (3,) and "U" not in audit(early, 4)[0]["A"],
        outcomes(audit(repaired, 6)[0], 6)["A"] == ("LATE", 6) and audit(repaired, 6)[1] == (3,),
        audit(repaired, 4) == audit(early, 4),
        audit([evidence("S", 1), evidence("I", 2), evidence("V", 3)], 4)[1] == (2,),
        audit([evidence("S", 1), evidence("R", 3, gen="old")], 4)[1] == (1,),
        audit(base + [evidence("S", 2, "B"), evidence("V", 4, "B")], 4)[1] == (4,),
        outcomes(audit((), 4)[0], 4)["B"] == ("PENDING", None),
        audit(base + [evidence("V", 2)], 4)[1] == (3,),
        audit([evidence(k, i + 1) for i, k in enumerate("SRVUT")], 5)[1] == (),
    )
    need(all(checks), "fixed contrasts")
    n = 0
    for seq in permutations("STIRVU"):
        observed, bad = audit([evidence(k, i) for i, k in enumerate(seq)], 5)
        need((observed["A"], bad) == oracle(seq), seq)
        n += 1
    print("same return at 3 and transport completion: adoption at 4 versus unproven")
    print("early adoption remains rejected; new proof at 6 is late, not backfilled")
    print(f"12 fixed checks; {n} independent order comparisons; synthetic only")

if __name__ == "__main__":
    main()
