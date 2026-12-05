import json
from fractions import Fraction as F
from math import floor
from pathlib import Path


def cell(p,size):
    ij=tuple(floor(x) for x in p)
    return ij if all(0<=i<n for i,n in zip(ij,size)) else None


def traverse(size,a,b):
    a,b=tuple(map(F,a)),tuple(map(F,b))
    if a==b:
        return []
    cuts={F(0),F(1)}
    for x,y,lim in zip(a,b,size):
        if x!=y:
            for line in range(lim+1):
                t=(line-x)/(y-x)
                if 0<t<1:
                    cuts.add(t)
    seq=[]
    bounds=sorted(cuts)
    for u,v in zip(bounds,bounds[1:]):
        mid=(u+v)/2
        g=cell(tuple(x+mid*(y-x) for x,y in zip(a,b)),size)
        if g is not None and (not seq or seq[-1]!=g):
            seq.append(g)
    return seq


def report(size,beam):
    a,b=tuple(map(F,beam['a'])),tuple(map(F,beam['b']))
    kind=beam.get('kind')
    if beam.get('aligned') is not True or kind not in ('trusted_no_return','hit') or a==b or cell(a,size) is None:
        return {'state':'unverified','free':[],'occupied':[],'unknown':size[0]*size[1]}
    end=cell(b,size) if kind=='hit' else None
    if kind=='hit' and end is None:
        return {'state':'unverified','free':[],'occupied':[],'unknown':size[0]*size[1]}
    seq=traverse(size,a,b)
    free=[x for x in seq if x!=end]
    occ=[end] if end is not None else []
    return {'state':'evidence','path':seq,'free':free,'occupied':occ,
            'unknown':size[0]*size[1]-len(free)-len(occ)}


def load():
    return json.loads(Path(__file__).with_name('cases.json').read_text())


if __name__=='__main__':
    cases=load()
    print(json.dumps({k:report(cases['grid'],beam) for k,beam in cases['beams'].items()},sort_keys=True))
