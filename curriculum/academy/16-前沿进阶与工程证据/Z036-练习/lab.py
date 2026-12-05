import argparse
from fractions import Fraction as F
from itertools import combinations_with_replacement, product
import json
from pathlib import Path


def grade(contact, covered, a, b):
    if contact == 'apart':
        return 'na'
    if contact != 'contact' or not covered:
        return 'unknown'
    lo, hi = a[0]-b[1], a[1]-b[0]
    mn = 0 if lo<=0<=hi else min(abs(lo),abs(hi))
    mx = max(abs(lo),abs(hi))
    return 'high' if mn>=2 else 'low' if mx<=1 else 'ambiguous'


def series(rows):
    end = None
    cum = 0
    result = []
    for start, stop, c, covered, a, b in rows:
        if stop <= start or (end is not None and start < end):
            return None
        status = grade(c,covered,a,b)
        if status != 'high' or start != end:
            cum = 0
        if status == 'high':
            cum += stop-start
        result.append([status,str(cum),str(stop) if cum>=2 else None])
        end = stop
    return result


def point(t0,t1,c='contact',a=2,b=0,covered=True):
    return t0,t1,c,covered,(a,a),(b,b)


def score(rows):
    out=dict(tp=0,tn=0,fp=0,fn=0,abstain_positive=0,abstain_negative=0,unlabeled=0)
    for reference, decision in rows:
        if reference is None:
            out['unlabeled']+=1
        elif decision is None:
            out['abstain_positive' if reference else 'abstain_negative']+=1
        else:
            out[('t' if reference==decision else 'f')+('p' if decision else 'n')]+=1
    out['comparable']=sum(out[k] for k in ('tp','tn','fp','fn'))
    out['reference_total']=len(rows)-out['unlabeled']
    return out


def grids():
    intervals = list(combinations_with_replacement(range(-3,4),2))
    classifications = [grade('contact',True,a,b) for a,b in product(intervals,repeat=2)]
    times = []
    for modes in product('hlsu',repeat=3):
        for sizes in product((F(1,2),F(1),F(2)),repeat=3):
            for gaps in product((0,F(1,2)),repeat=2):
                rows=[]
                t=0
                for i,(mode,size) in enumerate(zip(modes,sizes)):
                    if i:
                        t+=gaps[i-1]
                    rows.append(point(t,t+size,'apart' if mode=='s' else 'contact',
                                      0 if mode=='l' else 2,0,mode!='u'))
                    t+=size
                times.append(series(rows))
    return classifications,times


def main():
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    out=p.parse_args().out
    major=[point(0,1,a=3,b=3),point(1,2,a=0,b=3),point(2,3,a=0,b=3),
           (3,4,'contact',True,(2,4),(1,3)), point(4,6,'apart',3),point(6,7),
           point(8,9),point(9,10)]
    split=[point(0,F(1,2)),point(F(1,2),1),point(1,2)]
    counts=score([(1,1),(1,0),(1,None),(0,1),(0,0),(0,None),(None,1),(None,None)])
    grades,trajectories=grids()
    data=dict(model='paper-window-v1',main=series(major),split=series(split),
              long=series([point(0,3)]), overlap=series([point(0,2),point(1,3)]),
              detail=[grade('contact',True,(-4,-2),(0,0)),
                      grade('contact',True,(1,1),(0,0)),
                      grade('unproved',True,(3,3),(0,0)),
                      grade('contact',False,(3,3),(0,0))],
              score=counts,interval_grid=grades,time_grid=trajectories)
    out.mkdir()
    (out/'report.json').write_text(json.dumps(data,separators=(',',':'))+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
