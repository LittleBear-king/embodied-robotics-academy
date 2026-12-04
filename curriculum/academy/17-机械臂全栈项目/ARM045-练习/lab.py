from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import permutations,product
from pathlib import Path
import json

S={'A':(0,0,0),'B':(2,0,0),'C':(0,3,0),'D':(0,0,1)}
ROT=(1,0,2); SIGN=(-1,1,1); SHIFT=(10,20,30)

def rotate(p,perm,sign):
    return tuple(s*p[j] for j,s in zip(perm,sign))

def predict(p,perm,sign,shift):
    return tuple(x+y for x,y in zip(rotate(p,perm,sign),shift))

def make(points=S,shift=SHIFT):
    return {k:predict(v,ROT,SIGN,shift) for k,v in points.items()}

def orientations():
    for p in permutations(range(3)):
        odd=sum(p[i]>p[j] for i in range(3) for j in range(i+1,3))%2
        for s in product((-1,1),repeat=3):
            if s[0]*s[1]*s[2]==(-1)**odd:
                yield p,s

def fit(source,target):
    if set(source)!=set(target) or not source:
        return {'status':'identity_contract'}
    trials=[]
    for p,s in orientations():
        deltas=[tuple(y-x for x,y in zip(rotate(source[k],p,s),target[k])) for k in sorted(source)]
        t=tuple(F(sum(seq),len(seq)) for seq in zip(*deltas))
        residual={k:tuple(a-b for a,b in zip(predict(source[k],p,s,t),target[k])) for k in sorted(source)}
        cost=sum(x*x for row in residual.values() for x in row)
        trials.append((cost,p,s,t,residual))
    best=min(a[0] for a in trials)
    ties=[r for r in trials if r[0]==best]
    out={'status':'ambiguous' if len(ties)>1 else 'inexact' if best else 'exact',
         'cost':str(best),'ties':len(ties)}
    if len(ties)==1:
        _,p,s,t,err=ties[0]
        out.update(perm=p,sign=s,translation=list(map(str,t)),
                   residual={k:list(map(str,row)) for k,row in err.items()})
    return out

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    T=make(); flat={k:S[k] for k in 'ABC'}; line={k:S[k] for k in 'AB'}
    reflected={k:(x,y,60-z) for k,(x,y,z) in T.items()}
    drift={**T,'D':(10,20,32)}
    swap={**T,'B':T['C'],'C':T['B']}
    pairs={'full':(S,T),'reordered':(S,dict(reversed(tuple(T.items())))),
           'planar':(flat,make(flat)),'collinear':(line,make(line)),
           'reflection_full':(S,reflected),'reflection_planar':(flat,{k:reflected[k] for k in flat}),
           'stretch':(S,drift),'wrong_ids':(S,{**{k:T[k] for k in 'ABC'},'E':T['D']}),
           'swap_labels':(S,swap),'one_point':({'A':S['A']},{'A':T['A']})}
    grid={','.join(map(str,u)):fit(S,make(S,u)) for u in product((-1,0,2),repeat=3)}
    model=fit(S,T)
    holdout=predict((1,2,4),model['perm'],model['sign'],list(map(F,model['translation'])))
    report={'scope':'synthetic-discrete-SO3','cases':{k:fit(*v) for k,v in pairs.items()},
            'grid':grid,'holdout':{'source':[1,2,4],'result':list(map(str,holdout))}}
    (d/'report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n',encoding='utf-8')
