"""Exact held-out synchronization benchmark; all times synthetic milliseconds."""
from dataclasses import dataclass, replace
from fractions import Fraction as F

@dataclass(frozen=True)
class Marker:
    ident:str
    epoch:str
    src:int
    ref:int
    split:str
    fit:bool=False

def validate(rows):
    names, raw, last = set(), set(), {}
    for r in rows:
        if r.ident in names or (r.epoch,r.src) in raw:
            raise ValueError('duplicate anchor')
        names.add(r.ident)
        raw.add((r.epoch,r.src))
        if r.split not in ('cal','test') or (r.fit and r.split!='cal'):
            raise ValueError('fit uses holdout')
        if r.epoch in last and min(r.src-last[r.epoch][0],r.ref-last[r.epoch][1])<=0:
            raise ValueError('unordered epoch')
        last[r.epoch]=r.src,r.ref

def bench(rows, tolerance=F(1,2)):
    validate(rows)
    epochs={}
    for r in rows:
        epochs.setdefault(r.epoch,[]).append(r)
    out={}
    for epoch,g in epochs.items():
        fit=[r for r in g if r.fit]
        test=[r for r in g if r.split=='test']
        if len(fit)<2 or not test: raise ValueError('insufficient epoch evidence')
        a,b=fit[0],fit[-1]
        scale=F(b.ref-a.ref,b.src-a.src)
        offset=a.ref-scale*a.src
        if any(not a.src<=r.src<=b.src for r in test):
            raise ValueError('unsupported extrapolation')
        affine=[scale*r.src+offset-r.ref for r in test]
        fixed=[r.src+(a.ref-a.src)-r.ref for r in test]
        out[epoch]=fixed,affine,all(abs(x)<=tolerance for x in affine)
    return out

def main():
    rows=[Marker('a','boot0',0,10,'cal',True), Marker('b','boot0',100,111,'test'),
          Marker('c','boot0',200,212,'test'), Marker('d','boot0',300,313,'cal',True)]
    assert bench(rows)=={'boot0':([-1,-2],[0,0],True)}
    jumped=[replace(r,ref=r.ref+2) if r.ident=='c' else r for r in rows]
    assert bench(jumped)=={'boot0':([-1,-4],[0,-2],False)}
    for bad,why in [(rows+[rows[0]],'duplicate anchor'),
                    ([replace(r,fit=True) if r.ident=='b' else r for r in rows],'fit uses holdout'),
                    (rows+[Marker('e','boot0',400,414,'test')],'unsupported extrapolation'),
                    (rows+[Marker('f','boot1',0,500,'test')],'insufficient epoch evidence')]:
        try: bench(bad)
        except ValueError as e: assert str(e)==why
        else: raise AssertionError(why)
    print('fixed errors [-1,-2] ms; affine [0,0]; corrupted anchor [0,-2] rejected; four structural controls passed')
if __name__=='__main__': main()
