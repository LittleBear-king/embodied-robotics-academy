"""Inert exact-arithmetic geometry screening. No CAD, real design, or approval."""
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product


def fs(*values):
    return tuple(F(x) for x in values)


R=fs(".8","1","1.2","1.4")
L=fs(".6",".8","1","1.2")
G=fs(".7","1","1.3")
ENVELOPE,MIN_SCORE,HEAT_CAP=fs("2.65",".55",".88")
WATCH_MARGIN=F(".08")


@dataclass(frozen=True)
class Row:
    key: tuple
    score: F
    volume: F
    heat: F | None
    failures: tuple
    missing: tuple


def evaluate(r,l,g):
    score=r*r*l/(1+g/5)
    volume=r*r*(l+F(".30"))
    # Pure paper proxy, not a thermal model. Deliberate one record gap.
    heat=None if (r,l,g)==fs("1.2",".8","1") else (r*l*l+F(".2")*g)/(1+r/2)
    failures=tuple(k for k,bad in (("package",volume>ENVELOPE),
                      ("score floor",score<MIN_SCORE),
                      ("thermal",heat is not None and heat>HEAT_CAP)) if bad)
    missing=("thermal unknown",) if heat is None else ()
    return Row((r,l,g),score,volume,heat,failures,missing)


def dominates(a,b):
    u=(a.score,-a.volume,-a.heat)
    v=(b.score,-b.volume,-b.heat)
    return all(p>=q for p,q in zip(u,v)) and any(p>q for p,q in zip(u,v))


def skyline(rows):
    # Equal objective tuples remain separate identities.
    return tuple(p for p in rows if not any(dominates(q,p) for q in rows))


def prefix_skyline(rows):
    # Independent monotone ordering, querying only prior weak candidates.
    out=[]
    seen=[]
    for p in sorted(rows,key=lambda t:(-t.score,t.volume,t.heat,t.key)):
        if not any(q.volume<=p.volume and q.heat<=p.heat
                   and (q.score>p.score or q.volume<p.volume or q.heat<p.heat)
                   for q in seen):
            out.append(p)
        seen.append(p)
    return tuple(out)


def archive(rows):
    return tuple(r for r in rows if not r.failures and not r.missing
                 and min(ENVELOPE-r.volume,r.score-MIN_SCORE,HEAT_CAP-r.heat)<=WATCH_MARGIN)


def verify():
    rows=tuple(evaluate(r,l,g) for r,l,g in product(R,L,G))
    valid=tuple(q for q in rows if not q.failures and not q.missing)
    front=skyline(valid)
    tags=archive(rows)
    assert len(rows)==48 and len({row.key for row in rows})==48
    assert (len(valid),len(front),len(tags))==(20,8,5)
    assert set(front)==set(prefix_skyline(valid))
    duplicate=Row(fs("99","99","99"),front[0].score,front[0].volume,front[0].heat,(),())
    assert not dominates(duplicate,front[0]) and not dominates(front[0],duplicate)
    assert set(skyline(valid+(duplicate,)))==set(front+(duplicate,))
    assert {r.key for r in skyline(tuple(reversed(valid)))}=={r.key for r in front}
    assert all(any(dominates(q,p) for q in front) for p in valid if p not in front)
    hot=max((r for r in rows if r.failures==("thermal",)),key=lambda q:q.score)
    assert hot.score>max(r.score for r in front)
    assert len([r for r in rows if r.missing])==1
    assert all(not r.failures and not r.missing for r in front)
    assert all(not r.failures and not r.missing for r in tags)
    # Two witness computations independent of evaluate internals.
    assert hot.key == fs("1.4","1",".7") and hot.score == F(98,57) and hot.heat == F(77,85) and hot.volume == F(637,250)
    return rows,valid,front,tags,hot


if __name__=="__main__":
    rows,valid,front,tags,hot=verify()
    print("PASS: exhaustive <= and strict dominance, independent ordered front, and archive policy")
    print("grid/known feasible/Pareto/feasible near-boundary",len(rows),len(valid),len(front),len(tags))
    print("high score rejected on heat:",*[tuple(str(x) for x in hot.key),float(hot.score),float(hot.volume),float(hot.heat),hot.failures])
    print("unknown:",[tuple(str(e) for e in r.key) for r in rows if r.missing])
    print("feasible boundary archive:",[tuple(str(e) for e in r.key) for r in tags])
    for r in front:
        print("front",tuple(str(x) for x in r.key),*(round(float(z),6) for z in (r.score,r.volume,r.heat)))
    print("TEACHING ONLY: synthetic search, no product geometry, thermal rating, or manufacturing approval.")
