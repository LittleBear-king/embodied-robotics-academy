"""Synthetic deck snapshot only. No files, hardware, processes or clocks."""
from itertools import product
from fractions import Fraction

KEYS = ("version", "sheet", "mark", "style")
OLD = ("paper-b", 6, "plain")
NEW = ("paper-a", 0, "plain")

def build(version, sheet, mark, style):
    return tuple(zip(KEYS, (version, sheet, mark, style)))

def apply(pairs, prior):
    keys = [key for key, _ in pairs]
    if len(keys) != 4 or set(keys) != set(KEYS):
        return "shape", prior
    fields = dict(pairs)
    version, sheet, mark, style = (fields[key] for key in KEYS)
    if type(version) is not str or version not in ("v1", "v2"):
        return "version", prior
    if type(sheet) is not str or sheet != "paper-a":
        return "sheet", prior
    if type(mark) is not int:
        return "mark_type", prior
    limit = 4 if version == "v1" else 8
    if not -limit <= mark <= limit:
        return "mark_range", prior
    if type(style) is not str or style not in ("plain", "ring"):
        return "style", prior
    return "ready", (sheet, -2 * mark if version == "v1" else mark, style)

def oracle(pairs, prior):
    bins = [[value for key, value in pairs if key == k] for k in KEYS]
    if len(pairs) != sum(map(len, bins)) or [len(v) for v in bins] != [1] * 4:
        return "shape", prior
    (v,), (sheet,), (mark,), (style,) = bins
    grids = {
        "v1": {k: Fraction(k, 4) for k in range(-4, 5)},
        "v2": {k: Fraction(-k, 8) for k in range(-8, 9)},
    }
    if not any(isinstance(v, str) and v == k for k in grids):
        return "version", prior
    if not isinstance(sheet, str) or sheet != "paper-a":
        return "sheet", prior
    if not isinstance(mark, int) or isinstance(mark, bool):
        return "mark_type", prior
    if mark not in grids[v]:
        return "mark_range", prior
    if not any(isinstance(style, str) and style == k for k in ("plain", "ring")):
        return "style", prior
    answer, = [k for k, position in grids["v2"].items() if position == grids[v][mark]]
    return "ready", (sheet, answer, style)

def need(flag, details):
    if not flag:
        raise RuntimeError(details)

def main():
    anchors = (
        (build("v1", "paper-a", 4, "ring"), ("ready", ("paper-a",-8,"ring"))),
        (build("v1", "paper-a", -4, "plain"), ("ready", ("paper-a",8,"plain"))),
        (build("v2", "paper-a", 5, "ring"), ("ready", ("paper-a",5,"ring"))),
        (build("v1", "paper-a", 5, "plain"), ("mark_range", OLD)),
        (build("v2", "paper-a", True, "plain"), ("mark_type", OLD)),
        (build("v1", "paper-b", 0, "plain"), ("sheet", OLD)),
        (build("v3", "paper-a", 0, "plain"), ("version", OLD)),
        (build("v2", "paper-a", 0, "wide"), ("style", OLD)),
        (build("v2", "paper-a", 0, "plain") + (("mark", 8),), ("shape", OLD)),
        (build("v2", "paper-a", 0, "plain")[:-1], ("shape", OLD)),
    )
    for pairs, got in anchors:
        need(apply(pairs, OLD) == oracle(pairs, OLD) == got, ("anchor",pairs))
    count = 0
    for vals in product(("v1","v2","v3",1), ("paper-a","paper-b",None),
                        (*range(-10,11),None,False,2.0),
                        ("plain","ring","wide",None)):
        x = build(*vals)
        for pairs in (x,x[::-1],x[:-1],x+(("mark",0),),x[:-1]+(("notice",vals[-1]),)):
            for prior in (OLD,NEW):
                got = apply(pairs,prior)
                need(got == oracle(pairs,prior), ("disagree",pairs,prior))
                need(got[0] == "ready" or got[1] is prior, ("state changed",pairs,prior))
                if got[0] == "ready":
                    ready = got[1]
                    need(apply(build("v2", *ready), prior) == got, ("roundtrip",pairs))
                count += 1
    print(f"anchors={len(anchors)} cases={count} accepted-roundtrip=yes rejected-untouched=yes")
if __name__ == "__main__":
    main()
