"""Offline finite design-row identifiability audit on fictional coefficients."""
import argparse
import json
from fractions import Fraction as Q
from pathlib import Path

A=((1,1,0),(2,2,0),(-1,-1,0))
B=((1,-1,0),(0,0,1))
T=(2,1,4)
C=(1,2,7)
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def ts(a): return [str(x) for x in a]

def rank(rows):
    M=[list(map(Q,r)) for r in rows]
    if not M: return 0
    i=0
    for j in range(len(M[0])):
        p=next((k for k in range(i,len(M)) if M[k][j]),None)
        if p is None: continue
        M[i],M[p]=M[p],M[i]
        for k in range(i+1,len(M)):
            f=M[k][j]/M[i][j]
            M[k]=[x-f*y for x,y in zip(M[k],M[i])]
        i+=1
    return i

def target(rows,q):
    return rank(tuple(rows)+(q,))==rank(rows)
def contrast(name,q):
    ok=target(A,q)
    return dict(id=name,estimable_on_A=ok,identifiable_prediction=str(dot(q,T)) if ok else None,
                witnesses=ts((dot(q,T),dot(q,C))))

def solve_2(rows,y):
    (a,b),(c,d)=rows
    det=a*d-b*c
    if not det: raise ValueError("singular")
    return (y[0]*d-b*y[1])/det,(a*y[1]-c*y[0])/det

def build():
    e=Q(1,1000)
    ns=((1,1),(1,1+e))
    y=(3,3+e)
    near=dict(det=str(e),observed=ts(y),observation_delta=ts((0,e)),
              fitted=ts(solve_2(ns,y)),after=ts(solve_2(ns,(y[0],y[1]+e))))
    return dict(schema="Z017-paper-identifiability-v1",designs=[
           dict(id="A",rank=rank(A),outputs=ts(dot(k,T) for k in A),alternate=ts(dot(k,C) for k in A)),
           dict(id="repeated_A",rank=rank(A*8),count=24),
           dict(id="A_plus_first_hold",rank=rank(A+B[:1]),outputs=ts(dot(k,T) for k in A+B[:1])),
           dict(id="qualified_union",rank=rank(A+B),outputs=ts(dot(k,T) for k in A+B)),
           dict(id="unpaired_hold_excluded",rank=rank(A),eligible_count=len(A))],
           targets=[contrast("identified_sum",(1,1,0)),contrast("multiple_of_sum",(3,3,0)),
                    contrast("first_parameter",(1,0,0)),contrast("signed_difference",(1,-1,0)),
                    contrast("third_parameter",(0,0,1))],
           near_collinear=near)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    d=p.parse_args().new_dir; d.mkdir()
    (d/"report.json").write_text(json.dumps(build(),indent=2,sort_keys=True)+"\n",encoding="utf-8")
if __name__=="__main__":
    main()

