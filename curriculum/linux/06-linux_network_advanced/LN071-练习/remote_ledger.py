from itertools import permutations, product

EVENTS = "IWCNAD"
GEN = "two"
DEP = {"I": "", "W": "I", "C": "W", "N": "I", "A": "WN", "D": "W"}

def need(ok, detail):
    if not ok:
        raise RuntimeError(detail)

def audit(rows):
    proof, rejected = set(), []
    for i, (generation, kind, value) in enumerate(rows):
        if generation != GEN or value != 9 or kind in proof or not set(DEP[kind]) <= proof:
            rejected.append(i)
            continue
        proof.add(kind)
    return frozenset(proof), tuple(rejected)

def rows(sequence):
    return [(GEN, kind, 9) for kind in sequence]

def oracle(sequence):
    # Find the unique prefix-maximal admissible subsequence.
    admissible = []
    for flags in product((False, True), repeat=len(sequence)):
        indices = tuple(i for i, flag in enumerate(flags) if flag)
        seen = "".join(sequence[i] for i in indices)
        locations = {kind: i for i, kind in enumerate(seen)}
        if any(b in locations and (a not in locations or locations[a] >= locations[b])
               for a, b in ("IW", "WC", "IN", "WA", "NA", "WD")):
            continue
        admissible.append(tuple(flags))
    flags = max(admissible)
    return (frozenset(kind for kind, flag in zip(sequence, flags) if flag),
            tuple(i for i, flag in enumerate(flags) if not flag))

def readback(write_grid, capture, receipt, horizon):
    if not (0 <= capture <= receipt <= horizon):
        return None
    return ("one", 4) if capture < write_grid else (GEN, 9)

def main():
    early = audit(rows("INAWC"))
    late = audit(rows("INAWCA"))
    a = audit(rows("IWC"))
    b = audit(rows("IWCNA"))
    wrong = rows("IWC") + [("one", "N", 9)] + rows("A")
    checks = (
        a == (frozenset("IWC"), ()),
        b == (frozenset("IWCNA"), ()),
        ("C" in a[0]) == ("C" in b[0]) and ("A" in a[0]) != ("A" in b[0]),
        early == (frozenset("INWC"), (2,)),
        late == (frozenset("INWCA"), (2,)),
        audit(wrong) == (frozenset("IWC"), (3, 4)),
        audit(rows("IW") + [(GEN, "N", 4)] + rows("A"))[1] == (2, 3),
        audit(rows("IWD")) == (frozenset("IWD"), ()),
        readback(3, 2, 4, 5) == ("one", 4),
        readback(3, 3, 4, 5) == (GEN, 9),
        readback(3, 4, 2, 5) is None and readback(3, 2, 6, 5) is None,
    )
    need(all(checks), "fixed contrasts")
    n = 0
    for seq in permutations(EVENTS):
        need(audit(rows(seq)) == oracle(seq), seq)
        n += 1
    print("same local completion: adoption unproven/confirmed; early attempt refused even after later valid adoption")
    print("read results at identical receipt grid: old 4 / new 9; durable is independent of adoption")
    print(f"11 fixed checks; {n} independent permutation comparisons; synthetic only")

if __name__ == "__main__":
    main()
