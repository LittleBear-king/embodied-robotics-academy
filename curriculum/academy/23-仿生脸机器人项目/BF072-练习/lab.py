"""Integer trajectory toy. No sensors, media, simulator or control bus."""
from argparse import ArgumentParser
from fractions import Fraction
import json
from pathlib import Path

TRAIN=[(0,0,0),(1,1,3),(1,0,2),(0,1,1),(-1,-1,-3)]
TEST={
 'pulse':(0,[0,2,0,-2,0], [0,4,2,-4,-2]),
 'reverse':(0,[2,-2,2,0], [4,-2,2,2]),
 'gap':(None,[1,None,-1,0], [3,2,-1,-1]),
 'missing_reference':(0,[0,1,0],[0,None,1]),
}

def fit():
    pairs=[(a,b) for a in range(-4,5) for b in range(-4,5)
           if all(a*u+b*p==y for u,p,y in TRAIN)]
    if len(pairs)!=1: raise ValueError('ambiguous')
    # Fixed plateau baseline, estimated from plateau rows only.
    slopes={Fraction(y,u) for u,p,y in TRAIN if u and u==p}
    if len(slopes)!=1: raise ValueError('plateau baseline mismatch')
    return int(next(iter(slopes))),pairs[0]

def run_session(history,cmd,target,k,ab):
    result=[]
    prev=history
    for t,(u,y) in enumerate(zip(cmd,target)):
        s=None if u is None else k*u
        h=None if u is None or prev is None else ab[0]*u+ab[1]*prev
        why='missing_current' if u is None else 'missing_previous' if prev is None else 'ready'
        result.append(dict(t=t,u=u,previous=prev,ref=y,static=s,history=h,
                           history_state=why,paired=y is not None and h is not None))
        prev=u
    return result

def score(vals):
    return str(Fraction(sum(vals),len(vals))) if vals else None

def run():
    k,ab=fit()
    d={n:run_session(*args,k,ab) for n,args in TEST.items()}
    paired=[r for v in d.values() for r in v if r['paired']]
    return dict(lesson='BF072',synthetic=True,coefficients={'static':k,'history':ab},train=TRAIN,
                sessions=d,opportunities=sum(map(len,d.values())),paired=len(paired),
                paired_mae={n:score([abs(r[n]-r['ref']) for r in paired]) for n in ('static','history')},
                static_own_scored=sum(r['static'] is not None and r['ref'] is not None for v in d.values() for r in v),
                pair_witness={'current':0,'previous':[2,-2],'reference':[2,-2],
                              'static':[0,0]})

def main():
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path)
    d=p.parse_args().new_dir
    s=json.dumps(run(),sort_keys=True,indent=2)+'\n'
    if d:
        d.mkdir()
        (d/'report.json').write_text(s,encoding='utf-8')
    else: print(s,end='')

if __name__=='__main__': main()
