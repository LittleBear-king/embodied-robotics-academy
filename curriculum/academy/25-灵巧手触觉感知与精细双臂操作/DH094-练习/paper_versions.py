from itertools import product

def sheet(bundle, expected):
    desk, body = bundle
    same = desk[0] == body[0] == expected
    refs = desk[3] == body[1] and body[3] == desk[1]
    context = desk[2] == body[2]
    if not same or not context:
        return "scope"
    if not refs:
        return "reference"
    if not desk[1] or not body[1] or not expected or not desk[2]:
        return "absent"
    return "qualified"

def relational(bundle, expected):
    d, b = bundle
    binding = {(side, key, rev, ctx, ref) for side, (key, rev, ctx, ref) in enumerate(bundle)}
    admissible = [(dr, br, ctx) for side, key, dr, ctx, wantb in binding
                  for other, okey, br, octx, wantd in binding
                  if (side, other, key, okey, ctx) == (0, 1, expected, expected, octx)
                  and wantb == br and wantd == dr]
    if any(all(row) for row in admissible) and expected:
        return "qualified"
    scope = {(key, ctx) for side, key, rev, ctx, ref in binding if not side}
    rhs = {(key, ctx) for side, key, rev, ctx, ref in binding if side}
    if not any(key == expected for key, _ in scope & rhs):
        return "scope"
    return "absent" if admissible else "reference"

def compare(a, b):
    return a[0][0] == b[0][0] and all(sheet(x, a[0][0]) == "qualified" for x in (a,b)) and a == b

def main():
    rows = list(product(("A","B"), ("","1","2"), ("","blue","gold"), ("","1","2")))
    for d,b,k in product(rows,rows,("","A","B")):
        if sheet((d,b),k) != relational((d,b),k):
            raise RuntimeError("independent routes disagree")
    base = (("A","1","blue","2"),("A","2","blue","1"))
    changed = (("A","2","blue","2"),("A","2","blue","2"))
    for bundle, label in [
        (base,"qualified"), (changed,"qualified"),
        ((base[0], ("A","1","blue","1")),"reference"),
        ((base[0], ("A","2","gold","1")),"scope"),
        ((base[0], ("B","2","blue","1")),"scope"),
        ((("A","","blue","2"),("A","2","blue","")),"absent"),
        ((("A","1","","2"),("A","2","","1")),"absent"),
    ]:
        if sheet(bundle,"A") != label or relational(bundle,"A") != label:
            raise RuntimeError("named negative control")
    if compare(base,changed) or not compare(base,base):
        raise RuntimeError("mixed comparison")
    print(f"rows={len(rows)} worlds={len(rows)**2*3} named=9")

if __name__ == "__main__":
    main()
