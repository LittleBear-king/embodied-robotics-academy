from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json

orientations=((1,1,1),(1,-1,-1),(-1,1,-1),(-1,-1,1))
def fabricate(p,c,selection=(0,1,2,3)):
    return [(i,'D17',orientations[i],tuple(w-s*u for s,u,w in zip(orientations[i],p,c)))
            for i in selection]

def solve(rows):
    if len({r[0] for r in rows})!=len(rows):
        return {'status':'duplicate'}
    if any(r[1]!='D17' for r in rows):
        return {'status':'datum_mismatch'}
    if any(r[2] not in orientations for r in rows):
        return {'status':'orientation_contract'}
    p=[]; c=[]; missing=[]
    for j in range(3):
        means={}
        for sign in (1,-1):
            values=[t[j] for _,_,r,t in rows if r[j]==sign]
            if values:
                means[sign]=F(sum(values),len(values))
        if len(means)!=2:
            missing.append('xyz'[j])
            continue
        p.append((means[-1]-means[1])/2)
        c.append((means[-1]+means[1])/2)
    if missing:
        return {'status':'unidentifiable','axes':missing}
    eps=[[str(s*u+v-w) for s,u,v,w in zip(r,p,t,c)] for _,_,r,t in rows]
    score=sum(F(v)**2 for e in eps for v in e)
    return {'status':'exact' if not score else 'inconsistent','tip':list(map(str,p)),
            'pivot':list(map(str,c)), 'residual':eps,'square_sum':str(score)}

P=(2,-1,3); C=(10,20,30)
raw=fabricate(P,C)
def altered(row, d=(0,0,0), key=None, r=None):
    i,k,s,t=row
    return (i,k if key is None else key,s if r is None else r,tuple(a+b for a,b in zip(t,d)))

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    cases={
      'full':raw,'permuted':raw[::-1],'three_poses':fabricate(P,C,(0,1,2)),
      'about_x_only':fabricate(P,C,(0,1)), 'zero_span':fabricate(P,C,(0,)),
      'late_shift':[*raw[:3],altered(raw[3],(2,0,0))],
      'datum_switch':[*raw[:3],altered(raw[3],key='D18')],
      'bad_rotation':[*raw[:3],altered(raw[3],r=(-1,1,1))],
      'duplicated':[*raw,raw[0]],
    }
    grid={','.join(map(str,v)):solve(fabricate(v,C)) for v in product((-2,0,3),repeat=3)}
    hold_r=((0,-1,0),(1,0,0),(0,0,1))
    hold_t=(9,18,27)
    fits=solve(raw)
    predict=[str(sum(s*F(a) for s,a in zip(r,fits['tip']))+b) for r,b in zip(hold_r,hold_t)]
    (d/'report.json').write_text(json.dumps({'scope':'synthetic-pivot-only','raw_named':cases,
             'cards':{k:solve(v) for k,v in cases.items()},
             'grid':grid,'holdout':{'r':hold_r,'t':hold_t,'prediction':predict}},
             sort_keys=True,indent=2)+'\n',encoding='utf-8')
