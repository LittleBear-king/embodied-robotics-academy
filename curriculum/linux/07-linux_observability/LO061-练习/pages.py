"""Paper-only page accounting, no access to memory statistics."""
import argparse
from itertools import product

RESIDENT = frozenset("abcdef")
A = ((0,"g"), (1,"a"), (2,"a"), (3,"b"), (4,"c"), (5,"x"), (6,"h"))
B = ((0,"h"), (1,"d"), (2,"e"), (3,"f"), (4,"y"), (5,"z"), (6,"g"))


def require(ok):
    if not ok:
        raise RuntimeError("synthetic check failed")


def working(events, low, high):
    return {page for tick, page in events if low <= tick < high}


def split(resident, work):
    return len(resident), len(work), len(resident & work), len(resident - work), len(work - resident)


def run():
    wa, wb = working(A, 1, 6), working(B, 1, 6)
    a, b = split(RESIDENT, wa), split(RESIDENT, wb)
    require(a == (6,4,3,3,1))
    require(b == (6,5,3,3,2))
    require(len(wa | RESIDENT) == 7 and len(wb | RESIDENT) == 8)
    require(wa.isdisjoint(wb))
    require(working(A, 3, 6) == set("bcx"))
    require(working(B, 3, 6) == set("fyz"))
    worlds = [wa | {page for page, added in zip("gh", flags) if added} for flags in product((False,True), repeat=2)]
    require({len(world) for world in worlds} == {4,5,6})
    require({len(world & RESIDENT) for world in worlds} == {3})
    count = 0
    for reference in product("abc", repeat=5):
        events = tuple(enumerate(reference))
        for low in range(6):
            for high in range(low, 6):
                w = working(events, low, high)
                expected = {page for page in "abc" if page in reference[low:high]}
                require(w == expected)
                resident = {"a","c"}
                _, _, common, ro, wo = split(resident, w)
                require(common+ro == len(resident) and common+wo == len(w))
                count += 1
    require(count == 5103)
    return "LO061 offline: resident=6/6; working=4/5; intersection=3/3; resident-only=3/3; working-only=1/2; incomplete A working=[4,6]; grids=5103"


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--report", action="store_true", required=True)
    p.parse_args()
    print(run())
