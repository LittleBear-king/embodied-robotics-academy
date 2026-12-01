"""Synthetic reluctance network; normalized quantities, no motor design outputs."""
from fractions import Fraction as F
from typing import NamedTuple


class State(NamedTuple):
    u: F
    shared: F
    main: F
    bypass: F


def validate(rs, rm, rb):
    if rs < 0 or rm <= 0 or (rb is not None and rb <= 0):
        raise ValueError("nonnegative common and positive branch reluctances required")


def series_parallel(f, rs, rm, rb):
    validate(rs, rm, rb)
    f, rs, rm = map(F, (f, rs, rm))
    gb = F(0) if rb is None else 1/F(rb)
    req = 1/(1/rm + gb)
    shared = f/(rs + req)
    u = f - shared*rs
    return State(u, shared, u/rm, u*gb)


def node_balance(f, rs, rm, rb):
    validate(rs, rm, rb)
    f, rs, rm = map(F, (f, rs, rm))
    gb = F(0) if rb is None else 1/F(rb)
    u = f if rs == 0 else (f/rs)/(1/rs+1/rm+gb)
    main, bypass = u/rm, u*gb
    return State(u, main+bypass, main, bypass)


def source_hold_total(total, rs, rm, rb):
    """Counterfactual supply contract: given total flux, solve required source."""
    validate(rs, rm, rb)
    total, rs, rm = map(F, (total, rs, rm))
    gb = F(0) if rb is None else 1/F(rb)
    u = total/(1/rm+gb)
    return rs*total + u, State(u,total,u/rm,u*gb)


def verify():
    f, rs, rm = F(12), F(2), F(4)
    closed = series_parallel(f,rs,rm,None)
    opened = series_parallel(f,rs,rm,8)
    assert closed == State(F(8),F(2),F(2),F(0))
    assert opened == State(F(48,7),F(18,7),F(12,7),F(6,7))
    assert opened.shared > closed.shared and opened.main < closed.main
    assert opened.main/opened.shared == F(2,3)
    assert series_parallel(f,0,rm,None).main == series_parallel(f,0,rm,8).main == 3
    needed, fixed = source_hold_total(2,rs,rm,8)
    assert needed == F(28,3) and fixed.main == F(4,3)
    for source in (F(-12),F(0),F(12)):
        for shared in (F(0),F(".2"),F(2),F(20)):
            for leak in (None,F(32),F(8),F(4),F(1),F(".01")):
                x = series_parallel(source,shared,rm,leak)
                assert x == node_balance(source,shared,rm,leak)
                assert x.shared == x.main+x.bypass and shared*x.shared+x.u==source
                assert rm*x.main==x.u
                if leak is not None:
                    assert leak*x.bypass==x.u
                assert abs(x.main)<=abs(x.shared) and abs(x.bypass)<=abs(x.shared)
    samples = [series_parallel(f,rs,rm,r) for r in (None,32,8,4,1)]
    assert all(a.shared<b.shared and a.main>b.main
               for a,b in zip(samples,samples[1:]))
    for params in ((12,2,0,8),(12,-2,4,8),(12,2,4,0)):
        try:
            series_parallel(*params)
        except ValueError:
            pass
        else:
            raise AssertionError("unphysical model accepted")
    return samples


if __name__ == "__main__":
    rows=verify()
    print("PASS: analytic vs node, continuity and branch drops, fixed source vs fixed total")
    for leak, s in zip(("open","32","8","4","1"), rows):
        print("bypass reluctance",leak,"node/total/main/bypass",*[str(x) for x in s],
              "main share",str(s.main/s.shared))
    print("fixed total 2",source_hold_total(2,2,4,8))
    print("TEACHING ONLY: synthetic linear lumped circuit, no design approval.")
