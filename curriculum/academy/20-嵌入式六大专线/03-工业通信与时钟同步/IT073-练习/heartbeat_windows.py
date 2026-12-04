from itertools import product

A = ("A_to_B", 7, 4)
B = ("B_to_A", 7, 4)
OLD = ("A_to_B", 6, 4)
BOUNDS = {A: (3, 8), B: (4, 11)}


def watch(key, records, cut, coverage=True, issued=True):
    first, last = BOUNDS[key]
    if issued is False:
        return "NOT_ISSUED"
    if issued is not True:
        return "UNKNOWN"
    valid = {seen for label, role, occurred, seen in records
             if (label,role)==(key,"receiver") and first <= occurred <= seen <= min(last,cut)}
    if valid:
        return "HEARD"
    return "WAIT" if cut < last else "MISSED" if coverage else "UNKNOWN"


def both(a, b):
    if "MISSED" in (a,b):
        return "NOT_BIDIRECTIONAL"
    return "BIDIRECTIONAL" if a == b == "HEARD" else "UNPROVEN"


def main():
    def r(key=A,t=6,s=6,role="receiver"):
        return key,role,t,s

    anchors = [r(),r(B,9,9)]
    cases = [
        (watch(A,anchors,11),"HEARD"),
        (watch(B,anchors,11),"HEARD"),
        (watch(A,[r(B,6,6)],11),"MISSED"),
        (watch(B,[r()],11),"MISSED"),
        (watch(A,[r(OLD)],11),"MISSED"),
        (watch(A,[r(role="sender")],11),"MISSED"),
        (watch(A,[r(t=3,s=3)],11),"HEARD"),
        (watch(A,[r(t=2,s=3)],11),"MISSED"),
        (watch(A,[r(t=8,s=8)],8),"HEARD"),
        (watch(A,[r(t=8,s=9)],11),"MISSED"),
        (watch(A,[r(t=9,s=9)],11),"MISSED"),
        (watch(B,[r(B,9,9)],11),"HEARD"),
        (watch(B,[r(B,9,8)],11),"MISSED"),
        (watch(B,[],8),"WAIT"),
        (watch(A,[],8),"MISSED"),
        (watch(A,[],8,False),"UNKNOWN"),
        (watch(A,anchors,8,False),"HEARD"),
        (watch(A,[],11,issued=False),"NOT_ISSUED"),
        (watch(A,anchors,11,issued=None),"UNKNOWN"),
        (watch(A,anchors+anchors,11),"HEARD"),
        (watch(A,[],7),"WAIT"),
        (both("HEARD","HEARD"),"BIDIRECTIONAL"),
        (both("HEARD","MISSED"),"NOT_BIDIRECTIONAL"),
        (both("MISSED","HEARD"),"NOT_BIDIRECTIONAL"),
        (both("MISSED","UNKNOWN"),"NOT_BIDIRECTIONAL"),
        (both("HEARD","UNKNOWN"),"UNPROVEN"),
        (both("NOT_ISSUED","HEARD"),"UNPROVEN"),
        (both("WAIT","HEARD"),"UNPROVEN"),
    ]
    for i,(got,want) in enumerate(cases,1):
        if got != want:
            raise AssertionError((i,got,want))
    grid = 0
    for key, t, s, cut, actual, role, cover, issued in product(
            (A,B),range(2,13),range(2,13),range(5,13),(A,B,OLD),
            ("sender","receiver"),(False,True),(None,False,True)):
        first,last = BOUNDS[key]
        triangular = {(x,y) for y in range(first,min(last,cut)+1)
                      for x in range(first,y+1)}
        found = (t,s) in triangular and (actual,role)==(key,"receiver")
        want = ("NOT_ISSUED" if issued is False else "UNKNOWN" if issued is None else
                "HEARD" if found else "WAIT" if cut<last else
                "MISSED" if cover else "UNKNOWN")
        got = watch(key,[r(actual,t,s,role)],cut,cover,issued)
        if got != want:
            raise AssertionError((key,t,s,cut,actual,role,cover,issued,got,want))
        grid += 1
    print("SYNTHETIC ONLY: directional heartbeat windows; no devices, clocks or frames")
    print(f"PASS: {len(cases)} fixed cases; {grid} independent window contrasts")


if __name__ == "__main__":
    main()
