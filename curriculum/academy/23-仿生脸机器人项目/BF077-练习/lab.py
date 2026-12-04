"""Toy behavioral reference only. No device, raw voice, image or feedback."""
from argparse import ArgumentParser
from fractions import Fraction
from itertools import product
import json
from pathlib import Path

TRAIN={'paper-A':[(1,0,0,2),(0,1,0,1),(0,0,1,1),(-1,1,-1,-2),(0,0,0,0)]}
TEST={'paper-B':[(1,1,1,1),(1,1,1,2),(1,1,1,3),(-1,0,-1,2),
                 (-1,0,None,None),(-1,0,-1,1)],
      'paper-C':[(0,1,1,1),(0,0,1,0),(-1,1,-1,0),(-1,0,-1,-1),(1,0,1,0)]}
MODES=('zero','turn_only','learned')

def fit(train,test):
    if set(train)&set(test): raise ValueError('speaker overlap')
    pts=[x for v in train.values() for x in v]
    matches=[w for w in product(range(-2,3),repeat=3)
             if all(sum(a*b for a,b in zip(w,r[:3]))==r[3] for r in pts)]
    if len(matches)!=1: raise ValueError('underdetermined')
    return matches[0]

def limit(raw,last):
    pos=max(-3,min(3,raw))
    ref=max(last-1,min(last+1,pos))
    return pos,ref

def run():
    w=fit(TRAIN,TEST)
    out={}
    stats={}
    for speaker,rows in TEST.items():
        prior={n:0 for n in MODES}
        sums={n:0 for n in MODES}
        scored=0
        trace=[]
        for t,(turn,prosody,gaze,target) in enumerate(rows):
            eligible=None not in (turn,prosody,gaze)
            record=dict(t=t,cues=[turn,prosody,gaze],target=target,
                        eligible=eligible,actual_position=None,state='reference_only')
            raw=dict(zero=0,turn_only=2*turn,learned=sum(a*b for a,b in zip(w,(turn,prosody,gaze)))) if eligible else dict.fromkeys(MODES)
            scored+=int(eligible and target is not None)
            for k in MODES:
                want,value=(None,prior[k]) if not eligible else limit(raw[k],prior[k])
                record[k]=dict(raw=raw[k],after_position=want,reference=value,
                    rate_limited=want is not None and value!=want,
                    position_limited=want is not None and want!=raw[k])
                if eligible and target is not None: sums[k]+=abs(value-target)
                prior[k]=value
            trace.append(record)
        out[speaker]=trace
        stats[speaker]=dict(planned=len(rows),scored=scored,abs_sum=sums,
                           mae={k:str(Fraction(v,scored)) for k,v in sums.items()})
    return dict(lesson='BF077',synthetic=True,weights=w,train=TRAIN,holdout=out,scores=stats,
                observed_servo=False,contract={'reset':0,'position':[-3,3],'max_step':1,'unknown':'hold_ref_no_score'})

def main():
    p=ArgumentParser();p.add_argument('--new-dir',type=Path);d=p.parse_args().new_dir
    out=json.dumps(run(),sort_keys=True,indent=2)+'\n'
    if d:
        d.mkdir()
        (d/'report.json').write_text(out,encoding='utf-8')
    else: print(out,end='')
if __name__=='__main__':main()
