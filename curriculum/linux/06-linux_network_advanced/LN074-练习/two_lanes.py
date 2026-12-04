from itertools import permutations, product

DIRECTIONS = ("send", "receive")
NEXT = {"P": ("new", "queued"), "T": ("queued", "active"),
        "C": ("active", "terminal"), "E": ("active", "terminal"),
        "V": ("terminal", "seen"), "R": ("seen", "released")}

def need(ok, text):
    if not ok:
        raise RuntimeError(text)

def event(side, action, name="A", gen=2):
    return gen, side, name, action

def audit(events):
    stages, result, errors = {}, {}, []
    for i, (gen, side, name, action) in enumerate(events):
        k = side, name
        before, after = NEXT[action]
        if gen != 2 or side not in DIRECTIONS:
            errors.append((i, "SCOPE"))
        elif stages.get(k, "new") != before:
            errors.append((i, "ORDER"))
        elif action == "P" and any(s == side and stage == "queued" for (s, _), stage in stages.items()):
            errors.append((i, "CAPACITY"))
        else:
            stages[k] = after
            if action in ("C", "E"):
                result[k] = action
    return stages, result, tuple(errors)

def proj(x):
    stages, result, _ = x
    wait = tuple(sum(s == side and state == "queued" for (s, _), state in stages.items()) for side in DIRECTIONS)
    held = sum(state != "released" for state in stages.values())
    unread = sum(state == "terminal" for state in stages.values())
    released = sum(state == "released" for state in stages.values())
    return wait, held, unread, released

def trace(send, recv):
    return audit([event("send", a) for a in send] + [event("receive", a) for a in recv])

def oracle(seq):
    masks = []
    for mask in product((False, True), repeat=len(seq)):
        index = {(side, a): i for i, ((_, side, _, a), keep) in enumerate(zip(seq, mask)) if keep}
        if all((side, y) not in index or index.get((side, x), 99) < index[side, y]
               for side in DIRECTIONS for x, y in ("PT", "TC")):
            masks.append(mask)
    keep = max(masks)
    stages, result = {}, {}
    for row, flag in zip(seq, keep):
        if flag:
            _, side, name, k = row
            stages[side, name] = {"P": "queued", "T": "active", "C": "terminal"}[k]
            if k == "C":
                result[side, name] = k
    return stages, result, tuple((i, "ORDER") for i, flag in enumerate(keep) if not flag)

def main():
    sx = [event("send", a) for a in "PTCVR"]
    stale = sx[:-1] + [event("send", "R", gen=1)]
    checks = (
        proj(trace("", "")) == ((0, 0), 0, 0, 0),
        proj(trace("PT", "PT")) == ((0, 0), 2, 0, 0),
        proj(trace("PTC", "PTC")) == ((0, 0), 2, 2, 0),
        proj(trace("PTCVR", "PTCVR")) == ((0, 0), 0, 0, 2),
        proj(trace("PTCV", "P")) == ((0, 1), 2, 0, 0),
        trace("PTRCVR", "")[2] == ((2, "ORDER"),),
        trace("PTERVR", "")[0][("send", "A")] == "released" and trace("PTERVR", "")[1] == {("send", "A"): "E"},
        trace("PTC", "PV")[2] == ((4, "ORDER"),),
        audit(stale)[2] == ((4, "SCOPE"),) and proj(audit(stale))[1] == 1,
        audit([event("send", "P"), event("send", "P", "B")])[2] == ((1, "CAPACITY"),),
        proj(audit([event("send", "P"), event("send", "T"), event("send", "P", "B")])) ==
        ((1, 0), 2, 0, 0),
        trace("PTCVRR", "")[2] == ((5, "ORDER"),),
    )
    need(all(checks), "fixed contrasts")
    n = 0
    atoms = [event(side, a) for side in DIRECTIONS for a in "PTC"]
    for seq in permutations(atoms):
        need(audit(seq) == oracle(seq), seq)
        n += 1
    print("same wait=(0,0): initial/active/unread/released; held 0/2/2/0; released 0/0/0/2")
    print("early release rejected; opposite or old witness cannot settle current item")
    print(f"12 fixed checks; {n} independent lane-order comparisons; synthetic only")

if __name__ == "__main__":
    main()
