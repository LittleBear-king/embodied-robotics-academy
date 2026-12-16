def verdict(cues):
    if len(cues) < 2:
        return "COUNT"
    if any(not tag and not shape for tag, shape in cues):
        return "EMPTY"
    return "UNIQUE" if len(set(cues)) == len(cues) else "COLLISION"

cases = [
    ((("A","C"),("B","C")),"UNIQUE"),
    ((("A","C"),("A","C")),"COLLISION"),
    ((("A","C"),("A","T")),"UNIQUE"),
    ((("A",""),("B","")),"UNIQUE"),
    ((("","C"),("","T")),"UNIQUE"),
    ((("",""),("A","C")),"EMPTY"),
    ((("A","C"),("A","C"),("","")),"EMPTY"),
    ((("A","C"),),"COUNT"),
    ((("A","C"),("B","T"),("A","C")),"COLLISION")
]
for i, (cues, want) in enumerate(cases, 1):
    got = verdict(cues)
    if got != want:
        raise SystemExit(f"{i}: {got} != {want}")
    print(f"{i:02d} {got}")
