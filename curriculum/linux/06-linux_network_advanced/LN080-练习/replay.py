from itertools import permutations, product

JOBS = "AB"

def need(ok, why):
    if not ok:
        raise RuntimeError(why)

def row(kind, key="A", epoch="new"):
    return epoch, kind, key

def replay(rows):
    submitted, active, read, adopted, released = set(), set(), set(), set(), set()
    terminal = {}
    ready, rejected, batches = [], [], []
    for i, (epoch, kind, key) in enumerate(rows):
        if epoch != "new":
            rejected.append(i)
        elif kind == "P":
            if type(key) is not int or key < 1:
                rejected.append(i)
                continue
            chunk = tuple(ready[:key])
            del ready[:key]
            read.update(chunk)
            batches.append(chunk)
        elif key not in JOBS or len(key) != 1:
            rejected.append(i)
        elif kind == "S" and key not in submitted:
            submitted.add(key)
        elif kind == "D" and key in submitted and key not in active:
            active.add(key)
        elif kind in ("C", "E") and key in active and key not in terminal:
            terminal[key] = kind
            ready.append(key)
        elif kind == "U" and key in read and terminal[key] == "C" and key not in adopted:
            adopted.add(key)
        elif kind == "R" and key in read and key not in released:
            released.add(key)
        else:
            rejected.append(i)
    return dict(
        submitted=submitted, dispatched=active, terminal=terminal, read=read,
        adopted=adopted, released=released, unread=tuple(ready), batches=tuple(batches),
        rejected=tuple(rejected), physical="NOT-VERIFIED",
    )

def oracle(seq):
    admissible = []
    for mask in product((False, True), repeat=len(seq)):
        idx = {c: i for i, (c, keep) in enumerate(zip(seq, mask)) if keep}
        if "P" not in idx:
            continue
        if all(y not in idx or idx.get(x, 99) < idx[y] for x, y in ("SD", "DC", "PU", "PR", "CU", "CR")):
            admissible.append(mask)
    flags = max(admissible)
    ids = {k: i for i, (k, f) in enumerate(zip(seq, flags)) if f}
    read = "C" in ids and ids["C"] < ids["P"]
    if not read:
        # An early successful empty read cannot authorize a later completion.
        admissible = [m for m in admissible if not any(c in "UR" and f for c, f in zip(seq,m))]
        flags = max(admissible)
        ids = {k:i for i,(k,f) in enumerate(zip(seq, flags)) if f}
    return (
        "S" in ids, "D" in ids, "C" in ids, read, "U" in ids, "R" in ids,
        tuple(i for i, keep in enumerate(flags) if not keep),
    )

def main():
    base = [row("S"), row("S", "B"), row("D"), row("D", "B"), row("C"),
            row("E", "B"), row("P", 1), row("P", 1), row("U"), row("R"), row("R", "B")]
    normal = replay(base)
    early = replay(base[:6] + [row("U")] + base[6:])
    same_keys = {k for k in normal if k != "rejected"}
    checks = (
        normal["terminal"] == {"A": "C", "B": "E"} and normal["adopted"] == {"A"},
        normal["released"] == {"A", "B"} and normal["unread"] == () and normal["rejected"] == (),
        {k: normal[k] for k in same_keys} == {k: early[k] for k in same_keys} and early["rejected"] == (6,),
        replay(base[:6] + [row("U")] + base[6:8] + base[9:])["adopted"] == set(),
        replay(base[:6])["unread"] == ("A", "B"),
        replay(base[:7])["unread"] == ("B",),
        replay(base[:8] + [row("U", "B")])["rejected"] == (8,),
        replay(base[:8] + [row("R", epoch="old")])["released"] == set(),
        replay(base[:8] + [row("R"), row("U")])["adopted"] == {"A"},
        replay(base[:6] + [row("P", 0)])["unread"] == ("A", "B"),
        replay([row("P", 2)])["batches"] == ((),),
        normal["physical"] == early["physical"] == "NOT-VERIFIED",
    )
    need(all(checks), "fixed checks")
    n = 0
    for seq in permutations("SDCPUR"):
        out = replay([row(k, 1 if k == "P" else "A") for k in seq])
        calc = tuple("A" in out[k] for k in ("submitted", "dispatched", "terminal", "read", "adopted", "released")) + (out["rejected"],)
        need(calc == oracle(seq), seq)
        n += 1
    print("same terminals C/E, adoption A, released A+B; injected early A adoption rejected at index 6")
    print("full read cap=1 does not mean empty; history remains, physical NOT-VERIFIED")
    print(f"12 fixed checks; {n} independent replay comparisons; synthetic only")

if __name__ == "__main__":
    main()
