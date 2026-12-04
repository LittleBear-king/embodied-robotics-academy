"""Pure deterministic time arithmetic; never starts ROS, timers or tracers."""
from argparse import ArgumentParser
from fractions import Fraction
from pathlib import Path
import json

PLAN=[0,4,8,12,16,20]
WINDOWS={'whole':[0,21],'inner':[4,20]}

def card(starts, bad_index=None, slow_index=None):
    rows=[dict(slot=i,planned=t,start=s,finish=None if s is None else s+(7 if i==slow_index else 1),
               clock='other' if i==bad_index else 'paper') for i,(t,s) in enumerate(zip(PLAN,starts))]
    selected=[r['start'] if r['clock']=='paper' else None for r in rows]
    gaps=[None if a is None or b is None else b-a for a,b in zip(selected,selected[1:])]
    phase=[None if s is None else s-t for s,t in zip(selected,PLAN)]
    scores={}
    for name,(lo,hi) in WINDOWS.items():
        vals=[gap for a,b,gap in zip(selected,selected[1:],gaps)
              if gap is not None and lo<=a<hi and lo<=b<hi]
        ordered=sorted(vals)
        n=len(vals)
        scores[name]=dict(intervals=vals,n=n,mean=str(Fraction(sum(vals),n)) if n else None,
                          p50=ordered[(n+1)//2-1] if n else None,p90=ordered[(9*n+9)//10-1] if n else None,max=max(vals,default=None))
    distinct=all(v is not None and v>0 for v in gaps)
    return dict(rows=rows,phase=phase,gaps=gaps,metrics=scores,
                span_rate=str(Fraction(len(gaps),selected[-1]-selected[0])) if distinct else None,
                deadline_outcomes=['unknown' if x is None else 'late' if row['finish']-row['planned']>4 else 'on_time' for x,row in zip(phase,rows)])

def generate():
    return dict(lesson='BF083',synthetic=True,runtime_measured=False,unit='paper_tick',window_policy='both_starts_half_open',
                event='start',deadline_from_release=4,windows=WINDOWS,p90_rule='nearest_rank',
                cards={'steady':card(PLAN),'catchup':card([0,16,17,18,19,20]),
                       'missing':card([0,4,None,12,16,20]),
                       'wrong_clock':card(PLAN,2),'slow_finish':card(PLAN,slow_index=2)})

def main():
    p=ArgumentParser();p.add_argument('--new-dir',type=Path);d=p.parse_args().new_dir
    s=json.dumps(generate(),sort_keys=True,indent=2)+'\n'
    if d:
        d.mkdir();(d/'report.json').write_text(s,encoding='utf-8')
    else:print(s,end='')
if __name__=='__main__':main()
