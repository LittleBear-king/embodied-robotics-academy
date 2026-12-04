"""Model comparison in paper units only; no real timers or resource profiling."""
from argparse import ArgumentParser
from fractions import Fraction
import json
from pathlib import Path
METHODS=('table','linear','temporal')
ARTIFACT={
 'table':{'persistent':5,'state':0,'scratch':7,'compute_ticks':2},
 'linear':{'persistent':2,'state':1,'scratch':5,'compute_ticks':4},
 'temporal':{'persistent':8,'state':1,'scratch':15,'compute_ticks':7},
}
SET={
 'hold-A':[(0,0),(2,3),(-2,0),(0,-1)],
 'hold-B':[(1,1),(-1,0),(2,3),(None,None),(-2,-2)],
}
BUDGETS={'tight':(8,12,1),'compact':(10,8,1),'relaxed':(13,24,0),'too_fast':(5,24,0)}
LOOKUP={-2:-2,-1:-1,0:0,1:1,2:2}

def pred(k,x,last):
    if x is None or (last is None and k!='table'): return None
    if k=='table': return LOOKUP[x]
    if k=='linear': return x+last
    return x+last+max(0,x-last-1)

def run():
    outputs={}
    errors={k:[] for k in METHODS}
    own=dict.fromkeys(METHODS,0)
    for name, rows in SET.items():
        last=0
        out=[]
        for i,(x,y) in enumerate(rows):
            v={k:pred(k,x,last) for k in METHODS}
            common=(y is not None and all(z is not None for z in v.values()))
            out.append(dict(slot=i,current=x,previous=last,target=y,prediction=v,common=common))
            for k in METHODS:
                own[k]+=int(y is not None and v[k] is not None)
                if common:errors[k].append(abs(v[k]-y))
            last=x
        outputs[name]=out
    score={}
    for k in METHODS:
        a=ARTIFACT[k]
        warm=2+a['compute_ticks']
        worst=warm+4
        memory=sum(a[l] for l in ('persistent','state','scratch'))
        score[k]=dict(artifact=a,warm=warm,burst=worst,peak_memory=memory,
                      mae=str(Fraction(sum(errors[k]),len(errors[k]))),
                      paired=len(errors[k]),own_scored=own[k])
    choices={}
    for name,(deadline,memory,threshold) in BUDGETS.items():
        failure={}
        for k,s in score.items():
            failure[k]=[key for key,fail in (
                   ('deadline',s['burst']>deadline),('memory',s['peak_memory']>memory),
                   ('quality',Fraction(s['mae'])>threshold)) if fail]
        ready=[k for k in METHODS if not failure[k]]
        winner=min(ready,key=lambda k:(Fraction(score[k]['mae']),score[k]['burst'],score[k]['peak_memory']),default=None)
        choices[name]=dict(limits=[deadline,memory,threshold],fail=failure,chosen=winner)
    return dict(lesson='BF079',synthetic=True,hardware_measured=False,time_endpoint='paper_ingress_to_result',
                warm_fixed_overhead=2,burst_extra=4,opportunities=9,holdout=outputs,score=score,budgets=choices)

def main():
    p=ArgumentParser();p.add_argument('--new-dir',type=Path);d=p.parse_args().new_dir
    s=json.dumps(run(),sort_keys=True,indent=2)+'\n'
    if d:
        d.mkdir();(d/'report.json').write_text(s,encoding='utf-8')
    else:print(s,end='')
if __name__=='__main__':main()
