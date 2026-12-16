from collections import defaultdict
from itertools import product

QUERIES = tuple(product(("r1", "r2"), (0, 1)))
EVENTS = (
    ("L","r1",0,"amber"), ("L","r1",0,"blue"),
    ("R","r1",0,"gold"), ("L","r1",1,"amber"),
    ("R","r1",1,"gold"), ("L","r2",0,"amber"),
    ("R","r2",0,"gold"),
)

def indexed(rows):
    slots = defaultdict(set)
    for side, rev, tick, label in rows:
        slots[side, rev, tick].add(label)
    return tuple(tuple(tuple(sorted(slots[side, rev, tick])) for side in ("L","R"))
                 for rev, tick in QUERIES)

def projected(rows):
    result = []
    for rev, tick in QUERIES:
        pair = []
        for side in ("L", "R"):
            labels = sorted(label for s, v, t, label in rows
                            if s == side and v == rev and t == tick)
            pair.append(tuple(label for i, label in enumerate(labels)
                              if i == 0 or label != labels[i-1]))
        result.append(tuple(pair))
    return tuple(result)

def status(pair):
    if any(len(cell) > 1 for cell in pair):
        return "conflict"
    return "complete" if all(pair) else "pending"

def main():
    n = 0
    for width in range(6):
        for rows in product(EVENTS, repeat=width):
            a = indexed(rows)
            if a != projected(rows) or a != indexed(rows[::-1]):
                raise RuntimeError("replay mismatch")
            n += 1
    l, bad, r, l1, r1, l2, r2 = EVENTS
    tests = [
        ((l,r),0,(("amber",),("gold",)),"complete"),
        ((l,l,r),0,(("amber",),("gold",)),"complete"),
        ((l,bad,r),0,(("amber","blue"),("gold",)),"conflict"),
        ((l,r1),0,(("amber",),()),"pending"),
        ((l,r2),0,(("amber",),()),"pending"),
        ((r,),0,((),("gold",)),"pending"),
        ((l1,r1,l2,r2),2,(("amber",),("gold",)),"complete"),
        ((l,bad),0,(("amber","blue"),()),"conflict"),
        ((),3,((),()),"pending"),
    ]
    for rows, i, expected, label in tests:
        a, b = indexed(rows)[i], projected(rows)[i]
        if a != expected or b != expected or status(a) != label:
            raise RuntimeError("named case")
    print(f"logs={n} query_slots={n*len(QUERIES)} named={len(tests)}")

if __name__ == "__main__":
    main()
