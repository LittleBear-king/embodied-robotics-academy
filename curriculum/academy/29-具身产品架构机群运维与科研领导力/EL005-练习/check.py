from dataclasses import dataclass

@dataclass(frozen=True)
class Rect:
    name: str
    x: int
    y: int
    w: int
    h: int

SIZES = {"one": (2,2), "two": (2,2), "three": (2,1)}
INNER = (1,1,7,5)
KEEP = (5,2,6,4)

def rk(r):
    return r.x,r.y,r.x+r.w,r.y+r.h

def overlap(a,b):
    return max(a[0],b[0]) < min(a[2],b[2]) and max(a[1],b[1]) < min(a[3],b[3])

def grid(a):
    return {(x,y) for x in range(a[0],a[2]) for y in range(a[1],a[3])}

def identity(rows):
    ids = [r.name for r in rows]
    if len(ids) != len(set(ids)) or set(ids) != SIZES.keys():
        return False
    return all((r.w,r.h)==SIZES[r.name] for r in rows)

def intervals(rows):
    issue = set()
    if not identity(rows):
        return {"identity-or-size"}
    for i,r in enumerate(rows):
        x,y,x2,y2 = rk(r)
        if not (INNER[0] <= x and INNER[1] <= y and x2 <= INNER[2] and y2 <= INNER[3]):
            issue.add("margin")
        if overlap(rk(r),KEEP):
            issue.add("keep-clear")
        if any(overlap(rk(r),rk(other)) for other in rows[:i]):
            issue.add("overlap")
    return issue

def cells(rows):
    if not identity(rows):
        return {"identity-or-size"}
    good, protected = grid(INNER), grid(KEEP)
    seen, issue = set(), set()
    for r in rows:
        individual = grid(rk(r))
        if not individual <= good:
            issue.add("margin")
        if individual & protected:
            issue.add("keep-clear")
        if seen & individual:
            issue.add("overlap")
        seen |= individual
    return issue

def check(label, rows, want):
    got = intervals(rows)
    if got != cells(rows) or got != intervals(rows[::-1]) or got != want:
        raise AssertionError(f"{label}: {sorted(got)} != {sorted(want)}")
    print(f"{label}: {sorted(got)}")

def run():
    a = Rect("one",1,1,2,2)
    b = Rect("two",3,1,2,2)
    c = Rect("three",1,3,2,1)
    check("baseline including exact edge touch", [a,b,c], set())
    check("same area bad overlap", [a,Rect("two",2,1,2,2),c], {"overlap"})
    check("no overlap but outside required margin", [a,b,Rect("three",5,5,2,1)], {"margin"})
    check("no overlap but invades keep-clear cells", [a,b,Rect("three",5,3,2,1)], {"keep-clear"})
    check("missing item", [a,b], {"identity-or-size"})
    check("duplicate cannot replace third", [a,b,a], {"identity-or-size"})
    check("same area wrong dimensions", [a,b,Rect("three",1,3,1,2)], {"identity-or-size"})
    check("different compliant arrangement", [a,b,Rect("three",3,3,2,1)], set())
    check("unbounded compression not a substitute", [a,Rect("two",2,1,2,2),Rect("three",2,2,2,1)], {"overlap"})

if __name__ == "__main__":
    run()
