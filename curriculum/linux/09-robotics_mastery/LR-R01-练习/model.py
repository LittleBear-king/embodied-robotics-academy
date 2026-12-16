def check(card, rev, key, rect):
    if card != rev:
        return "REV"
    if key not in ("D", "W"):
        return "KEY"
    x, y, w, h = rect
    if not (0 <= x <= 12 and 0 <= y <= 8 and 0 < w <= 12-x and 0 < h <= 8-y):
        return "BOX"
    return "PASS"

cases = [
    ("B","B","D",(2,3,4,2),"PASS"),
    ("A","B","D",(2,3,4,2),"REV"),
    ("B","B","P",(2,3,4,2),"KEY"),
    ("B","B","D",(2,3,0,2),"BOX"),
    ("B","B","W",(11,7,1,1),"PASS"),
    ("B","B","W",(11,7,2,1),"BOX"),
    ("B","B","D",(1,8,1,1),"BOX"),
    ("A","B","P",(1,8,1,1),"REV"),
]
for i, (*args, want) in enumerate(cases, 1):
    got = check(*args)
    if want != got:
        raise SystemExit(f"case {i}: expected {want}, got {got}")
    print(f"{i:02d} {got}")
