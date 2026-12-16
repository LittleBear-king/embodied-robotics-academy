CAT = {
    ("P","A"): (("K","old","S"),),
    ("P","B"): (("K","new","L"),("T","t","C"),("D","d","L"),("D","other","L")),
    ("Q","B"): (("K","outside","L"),)
}
def check(pkg, rev, ref, expected):
    if not any(p == pkg for p, _ in CAT):
        return "PACKAGE"
    rows = CAT.get((pkg,rev))
    if rows is None:
        return "REV"
    hits = [(key, kind) for ident, key, kind in rows if ident == ref]
    if not hits:
        return "MISSING"
    if len(hits) != 1:
        return "DUP"
    key, kind = hits[0]
    return "OK:"+key if kind == expected else "TYPE"

cases = (
    ("P","B","K","L","OK:new"),
    ("P","A","K","L","TYPE"),
    ("P","A","K","S","OK:old"),
    ("P","C","K","L","REV"),
    ("R","B","K","L","PACKAGE"),
    ("P","B","Z","L","MISSING"),
    ("P","B","D","L","DUP"),
    ("P","B","T","C","OK:t"),
    ("Q","B","K","L","OK:outside"),
    ("P","B","D","S","DUP"),
    ("P","A","T","C","MISSING")
)
for i, (*args, want) in enumerate(cases, 1):
    got = check(*args)
    if got != want:
        raise SystemExit(f"{i}: {got} != {want}")
    print(f"{i:02d} {got}")
