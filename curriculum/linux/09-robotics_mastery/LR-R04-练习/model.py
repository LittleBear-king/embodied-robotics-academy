ROWS = (
    ("A","LOW","X1"),("A","LOW","X1"),("A","BASE","X1"),
    ("B","LOW","Y1"),("A","TOP","X2"),("B","TOP","Y2"),
    ("A","HALL","X2"),("A","HALL","X3")
)
def classify(place, alias):
    if place and not any(p == place for p, _, _ in ROWS):
        return "SCOPE"
    hits = {k for p, a, k in ROWS if a == alias and (not place or p == place)}
    if not hits:
        return "NONE"
    if len(hits) != 1:
        return "AMBIG"
    return "ONE:"+hits.pop()
cases = [
    ("A","LOW","ONE:X1"), ("B","LOW","ONE:Y1"),
    ("","LOW","AMBIG"), ("A","BASE","ONE:X1"),
    ("","BASE","ONE:X1"), ("A","HALL","AMBIG"),
    ("B","BASE","NONE"), ("C","LOW","SCOPE"),
    ("A","base","NONE"), ("","Z","NONE")
]
for i, (place, alias, want) in enumerate(cases, 1):
    got = classify(place, alias)
    if got != want:
        raise SystemExit(f"{i}: {got} != {want}")
    print(f"{i:02d} {got}")
