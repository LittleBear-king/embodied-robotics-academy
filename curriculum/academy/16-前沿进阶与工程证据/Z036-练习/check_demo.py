import argparse
from fractions import Fraction
from itertools import product
import json
from pathlib import Path


def require(ok,name):
    if not ok:
        raise SystemExit('failed: '+name)


def main():
    p=argparse.ArgumentParser(); p.add_argument('report',type=Path)
    d=json.loads(p.parse_args().report.read_text(encoding='utf-8'))
    H,L,A,S,U='high','low','ambiguous','na','unknown'
    require(set(d)==set('model main split long overlap detail score interval_grid time_grid'.split())
            and d['model']=='paper-window-v1','schema')
    require(d['main']==[[L,'0',None],[H,'1',None],[H,'2','3'],[A,'0',None],
                        [S,'0',None],[H,'1',None],[H,'1',None],[H,'2','10']],'main card')
    require(d['split']==[[H,'1/2',None],[H,'1',None],[H,'2','2']]
            and d['long']==[[H,'3','3']] and d['overlap'] is None,'time boundary cards')
    require(d['detail']==[H,L,U,U],'point cards')
    require(d['score']==dict(tp=1,tn=1,fp=1,fn=1,abstain_positive=1,abstain_negative=1,
                             unlabeled=2,comparable=4,reference_total=6),'manual confusion')
    # Cartesian corner extrema and signed half-line membership, not magnitude bounds.
    intervals=[(a,b) for a in range(-3,4) for b in range(a,4)]
    exp=[]
    for a,b in product(intervals,repeat=2):
        vals=[x-y for x in a for y in b]
        exp.append(H if min(vals)>=2 or max(vals)<=-2 else L if
                   all(-1<=z<=1 for z in vals) else A)
    require(d['interval_grid']==exp,'independent signed range')
    # Half-tick integer time, scan upstream from each suffix end to derive
    # extent by endpoint subtraction, not a forward accumulated register.
    traces=[]
    labels={'h':H,'l':L,'s':S,'u':U}
    for kinds in product('hlsu',repeat=3):
        for a,b,c in product((1,2,4),repeat=3):
            for g1,g2 in product((0,1),repeat=2):
                starts=[0,a+g1,a+g1+b+g2]
                ends=[a,a+g1+b,a+g1+b+g2+c]
                record=[]
                for j,tag in enumerate(kinds):
                    duration=0
                    if tag=='h':
                        i=j
                        while i and starts[i]==ends[i-1] and kinds[i-1]=='h':
                            i-=1
                        duration=ends[j]-starts[i]
                    record.append([labels[tag],str(Fraction(duration,2)),
                                   str(Fraction(ends[j],2)) if duration>=4 else None])
                traces.append(record)
    require(d['time_grid']==traces,'independent endpoint subtraction')
    print(f'Z036 PASS: 8 main windows, 4 detail gates, {len(exp)} speed rectangles, {len(traces)} traces')


if __name__=='__main__':
    main()
