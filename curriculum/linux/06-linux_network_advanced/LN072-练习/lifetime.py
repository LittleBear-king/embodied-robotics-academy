from itertools import permutations, product

STEPS = "OBCFQR"
EPOCH = "second"

def need(ok, reason):
    if not ok:
        raise RuntimeError(reason)

def row(kind, gen=EPOCH, job="A", lo=5, length=1, access="look"):
    return gen, kind, job, lo, length, access

def audit(rows):
    stage, pending = "NONE", set()
    used, rejected = set(), []
    for i, (gen, kind, job, lo, n, access) in enumerate(rows):
        if gen != EPOCH:
            rejected.append((i, "EPOCH"))
        elif kind == "O" and stage == "NONE":
            stage = "OPEN"
        elif kind == "B" and stage == "OPEN" and job not in used:
            if access != "look":
                rejected.append((i, "MODE"))
            elif not (2 <= lo < 6 and 0 < n <= 6 - lo):
                rejected.append((i, "RANGE"))
            else:
                used.add(job)
                pending.add(job)
        elif kind == "C" and stage == "OPEN":
            stage = "DRAIN"
        elif kind == "F" and job in pending:
            pending.remove(job)
        elif kind == "Q" and stage == "DRAIN" and not pending:
            stage = "QUIET"
        elif kind == "R" and stage == "QUIET":
            stage = "RELEASED"
        else:
            rejected.append((i, "ORDER"))
    return stage, frozenset(pending), tuple(rejected)

def oracle(seq):
    # Contract over admissible subsets; each operation appears at most once here.
    candidates = []
    for flags in product((False, True), repeat=len(seq)):
        idx = {k: i for i, (k, enabled) in enumerate(zip(seq, flags)) if enabled}
        if any(y in idx and (x not in idx or idx[x] >= idx[y])
               for x, y in ("OB", "OC", "BF", "CQ", "QR")):
            continue
        if "B" in idx and "C" in idx and idx["B"] > idx["C"]:
            continue
        if "B" in idx and "Q" in idx and ("F" not in idx or idx["F"] > idx["Q"]):
            continue
        candidates.append(flags)
    flags = max(candidates)
    kept = {k for k, flag in zip(seq, flags) if flag}
    stage = next((v for k, v in [("R", "RELEASED"), ("Q", "QUIET"), ("C", "DRAIN"), ("O", "OPEN")] if k in kept), "NONE")
    return (stage, frozenset("A" if "B" in kept and "F" not in kept else ""),
            tuple((i, "ORDER") for i, flag in enumerate(flags) if not flag))

def trace(seq):
    return audit(map(row, seq))

def main():
    checks = (
        trace("OBCFQR") == ("RELEASED", frozenset(), ()),
        trace("OBCRFQ") == ("QUIET", frozenset(), ((3, "ORDER"),)),
        trace("OBCRFQR") == ("RELEASED", frozenset(), ((3, "ORDER"),)),
        trace("OBCQFR") == ("DRAIN", frozenset(), ((3, "ORDER"), (5, "ORDER"))),
        trace("OCQR") == ("RELEASED", frozenset(), ()),
        trace("OCBQR")[-1] == ((2, "ORDER"),),
        audit([row("O"), row("B", length=2)])[-1] == ((1, "RANGE"),),
        audit([row("O"), row("B", lo=6, length=0)])[-1] == ((1, "RANGE"),),
        audit([row("O"), row("B", access="edit")])[-1] == ((1, "MODE"),),
        audit([row(k) for k in "OBC"] + [row("F", gen="first"), row("Q"), row("R")]) ==
        ("DRAIN", frozenset("A"), ((3, "EPOCH"), (4, "ORDER"), (5, "ORDER"))),
        audit([row(k) for k in "OBF"] + [row("B"), row("C"), row("Q"), row("R")]) ==
        ("RELEASED", frozenset(), ((3, "ORDER"),)),
        audit([row(k) for k in "OBC"] + [row("F", job="B"), row("F"), row("Q"), row("R")]) ==
        ("RELEASED", frozenset(), ((3, "ORDER"),)),
    )
    need(all(checks), "fixed contrasts")
    total = 0
    for seq in permutations(STEPS):
        need(trace(seq) == oracle(seq), seq)
        total += 1
    print("close stops admissions, not outstanding work; early release refused; later valid release keeps rejection history")
    print("same label from old epoch cannot settle current use; range [2,6), only look")
    print(f"12 fixed checks; {total} independent lifecycle permutations; synthetic only")

if __name__ == "__main__":
    main()
