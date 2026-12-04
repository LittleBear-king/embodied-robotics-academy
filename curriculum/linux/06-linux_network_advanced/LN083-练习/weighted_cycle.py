from fractions import Fraction
from itertools import cycle, product

def need(ok, why):
    if not ok:
        raise RuntimeError(why)

def serve(a, b, pattern):
    remaining = {"A": a, "B": b}
    served = []
    for key in cycle(pattern):
        if len(served) == a + b:
            break
        if remaining[key]:
            remaining[key] -= 1
            served.append(key)
    return tuple(served)

def oracle(a, b, pattern):
    # Direct ordinal-to-calendar mapping, then compress skipped empty slots.
    ranked = []
    for key, n in (("A", a), ("B", b)):
        slots = [i for i, k in enumerate(pattern) if k == key]
        for j in range(n):
            rounds, within = divmod(j, len(slots))
            ranked.append((rounds * len(pattern) + slots[within], key))
    return tuple(key for _, key in sorted(ranked))

def measure(track):
    return {k: tuple(i for i, x in enumerate(track, 1) if x == k) for k in "AB"}

def share(track, horizon):
    return tuple(track[:horizon].count(k) for k in "AB")

def normalized_pair(track, horizon, weights):
    fractions = [Fraction(n,w) for n,w in zip(share(track,horizon), weights)]
    return tuple(fractions)

def main():
    block = serve(6, 2, "AAAB")
    split = serve(6, 2, "ABAA")
    equal = serve(6, 2, "AB")
    checks = (
        measure(block) == {"A": (1,2,3,5,6,7), "B": (4,8)},
        measure(split) == {"A": (1,3,4,5,7,8), "B": (2,6)},
        measure(equal) == {"A": (1,3,5,6,7,8), "B": (2,4)},
        share(block,4) == share(split,4) == (3,1) and share(equal,4) == (2,2),
        share(block,2) == (2,0) and share(split,2) == (1,1),
        all(share(t,8) == (6,2) for t in (block,split,equal)),
        normalized_pair(block,4,(3,1)) == normalized_pair(split,4,(3,1)) == (1,1),
        max(measure(block)["B"]) > 7 >= max(measure(split)["B"])
        and max(measure(split)["A"]) > 7 >= max(measure(block)["A"]),
        serve(0,0,"AB") == () and serve(0,3,"AAAB") == ("B",)*3,
    )
    need(all(checks), "fixed contrasts")
    n = 0
    for size in range(2,6):
        for letters in product("AB",repeat=size):
            if len(set(letters)) != 2:
                continue
            for a,b in product(range(7), repeat=2):
                need(serve(a,b,letters) == oracle(a,b,letters), (a,b,letters))
                n += 1
    print("same 3:1 cycle share and overall 8; B tail block/split 8/6; A tail 7/8")
    print("tick 2 A:B block 2:0, split 1:1; equal weights also end 6:2")
    print(f"9 fixed checks; {n} independent per-ticket rank comparisons; synthetic only")

if __name__ == "__main__":
    main()
