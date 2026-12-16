from fractions import Fraction as F
from itertools import product

PAGES = tuple(range(9))
BASE = ((0,0),(4,4),(8,2))
LABELS = ((0,3,"line"),(3,6,"color"),(6,9,"archive"))
KINDS = {"line","color","archive"}


def check(label, got, expected):
    if got != expected:
        raise ValueError(f"{label}: {got!r} != {expected!r}")


def direct(pages, anchors):
    keys = dict(anchors)
    if len(keys) != len(anchors) or not set(keys).issubset(pages):
        raise ValueError("invalid or duplicate anchor page")
    ordered = sorted(keys)
    values = {}
    for k in pages:
        if k in keys:
            values[k] = F(keys[k])
        else:
            for i,j in zip(ordered,ordered[1:]):
                if i < k < j:
                    values[k] = F((j-k)*keys[i]+(k-i)*keys[j],j-i)
                    break
    return tuple(values.get(k) for k in pages)


def step(pages, anchors):
    b = sorted(anchors)
    if any(i not in pages for i,_ in b) or any(i == j for (i,_),(j,_) in zip(b,b[1:])):
        raise ValueError("invalid or duplicate anchor page")
    values = {i:F(v) for i,v in b}
    for (i,x),(j,y) in zip(b,b[1:]):
        dx = (F(y)-x)/(j-i)
        z = F(x)
        for k in range(i+1,j+1):
            z += dx
            if k == j:
                check("reaches next explicit paper anchor", z, y)
            values[k] = z
    return tuple(values.get(k) for k in pages)


def direct_labels(pages, spans):
    if any(a>b or label not in KINDS for a,b,label in spans):
        raise ValueError("invalid paper label span")
    return tuple(tuple(label for a,b,label in spans if a<=k<b) for k in pages)


def spread_labels(pages, spans):
    by = {k:[] for k in pages}
    for a,b,label in spans:
        if b<a or label not in KINDS:
            raise ValueError("invalid paper label span")
        for k in range(a,b):
            if k in by:
                by[k].append(label)
    return tuple(tuple(by[k]) for k in pages)


def main():
    values=direct(PAGES,BASE)
    labels=direct_labels(PAGES,LABELS)
    check("fixed values", values, (0,1,2,3,4,F(7,2),3,F(5,2),2))
    check("fixed labels", labels, tuple((s,) for s in ["line"]*3+["color"]*3+["archive"]*3))
    check("same score then different paper category",
          (values[3],values[6],labels[3],labels[6]), (3,3,("color",),("archive",)))
    changed = ((0,4,"line"),(4,7,"color"),(7,9,"archive"))
    check("label-only move", tuple(k for k in PAGES if labels[k] != spread_labels(PAGES,changed)[k]), (3,6))
    check("score-only move", step(PAGES,((0,0),(8,2)))[6], F(3,2))
    check("collinear inserted anchor keeps expression",
          step(PAGES,((0,0),(2,2),(4,4),(8,2))), values)
    check("no extrapolation", direct(PAGES,((2,2),(6,6))), (None,None,2,3,4,5,6,None,None))
    check("one page is an explicit value", step((0,),((0,0),)), (0,))
    conflict = ((0,4,"line"),(3,6,"color"),(7,9,"archive"))
    altered = spread_labels(PAGES,conflict)
    check("equal total width can conceal gaps and overlaps",
          (sum(len(row) for row in altered),altered[3],altered[6]), (9,("line","color"),()))
    for function, sample, expected in (
        (step, ((0,0),(0,1)), "invalid or duplicate anchor page"),
        (direct_labels, ((4,3,"line"),), "invalid paper label span"),
    ):
        try:
            function(PAGES,sample)
        except ValueError as exc:
            check("exact reason for invalid input",str(exc),expected)
        else:
            raise ValueError("invalid paper input accepted")

    def make_spans(i,j):
        return ((0,i,"line"),(i,j,"color"),(j,9,"archive"))
    variants = tuple(make_spans(i,j) for i,j in ((2,6),(3,6),(4,7)))
    cases = 0
    for score, spans in product(product(range(4),repeat=3),variants):
        anchors = tuple(zip((0,4,8),score))
        check("independent reading of all paper values",direct(PAGES,anchors),step(PAGES,anchors))
        check("independent reading of all paper labels",direct_labels(PAGES,spans),spread_labels(PAGES,spans))
        cases += 1
    check("exact finite coverage",cases,192)
    print("HM049 offline illustrated-book values and labels PASS")
    print(f"score variants=64; paired layout cases={cases}; named page comparisons per field={cases*len(PAGES)}")
    print("fixed endpoint, source, overlap, gap, and isolated edit witnesses PASS")


if __name__ == "__main__":
    main()
