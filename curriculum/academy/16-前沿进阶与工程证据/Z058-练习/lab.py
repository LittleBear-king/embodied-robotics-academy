from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,sys
refs={'step':[0,1,1,1,1,1,1],'ramp':list(range(7)),
      'square':[k*k for k in range(7)],'pulse':[0,1,1,0,0,0,0],
      'triangle':[0,1,2,1,0,0,0],'same_end_smooth':[0,1,2,3,4],
      'same_end_late':[0,0,2,4,4],'wave_start':[0,1,0,-1,0,1,0,-1,0]}
periods={'wave4':[0,1,0,-1], 'wave2':[1,-1]}
def sample(ref,x,k=F(1,2)):
    rows=[]
    for i,r in enumerate(ref):
        e=r-x
        u=k*e
        rows.append([i,*map(str,(r,x,e)),str(u) if i+1<len(ref) else None])
        x=x+u
    return rows
def periodic(r,k=F(1,2)):
    zero=sample(r+r[:1],F(0),k)
    last=F(zero[-1][2])
    init=last/(1-(1-k)**len(r))
    return sample(r+r[:1],init,k)
def metrics(rows):
    es=[F(r[3]) for r in rows]
    return list(map(str,(es[-1],max(map(abs,es)),sum(es),sum(map(abs,es)))))
def grids():
    n=0
    for ref,x,k in product(product(range(-2,3),repeat=4),(-2,0,1),(F(1,4),F(1,2),F(1),F(3,2))):
        rr=sample(ref,F(x),k)
        m=sample([-v for v in ref],F(-x),k)
        s=sample([v+7 for v in ref],F(x+7),k)
        for A,B,C in zip(rr,m,s):
            if any(F(A[i])!=-F(B[i]) for i in (1,2,3)) or F(C[2])-F(A[2])!=7 or C[3:]!=A[3:]:
                raise ValueError('symmetry')
        n+=1
    return n
def main():
    if len(sys.argv)!=2: raise SystemExit('usage: lab.py NEW_DIR')
    dst=Path(sys.argv[1])
    cases={key:sample(r,F(0)) for key,r in refs.items()}
    stable={key:periodic(r) for key,r in periods.items()}
    x0,x1=[F(row[2]) for row in stable['wave4'][:2]]
    en=[F(row[3]) for row in stable['wave4'][:-1]]
    tr=cases['triangle']
    summary={'wave4_sample_peak':str(max(abs(F(row[2])) for row in stable['wave4'][:-1])),
             'wave4_amp2':str(x0*x0+x1*x1),
             'wave4_signed_mean':str(sum(en)/4),'wave4_abs_mean':str(sum(map(abs,en))/4),
             'wave4_mse':str(sum(e*e for e in en)/4),
             'triangle_reference_fall':next(i for i in range(len(tr)-1) if F(tr[i+1][1])<F(tr[i][1])),
             'triangle_applied_fall':next(row[0] for row in tr if row[-1] is not None and F(row[-1])<0)}
    dst.mkdir()
    out={'schema':'Z058.paper.v1','columns':['k','reference','position','error','increment_to_next'],
         'cases':cases,'stable':stable,'summary':summary,'metrics':{key:metrics(v) for key,v in cases.items()},
         'grid':grids()}
    (dst/'report.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n',encoding='utf8')
if __name__=='__main__': main()
