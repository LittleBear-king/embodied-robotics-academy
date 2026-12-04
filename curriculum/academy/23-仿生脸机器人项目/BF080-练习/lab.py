"""Pseudoblind arithmetic then toy fallback replay. No human tests or real execution."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

FIT=['paper-train']
TARGET={'paper-B':[0,1,2,1,0],'paper-C':[0,-1,-2,-1,0]}
PACKET={
 'K3':{'paper-B':[0,1,1,0,0],'paper-C':[0,-1,-1,0,0]},
 'P8':{'paper-B':[0,1,2,1,0],'paper-C':[0,-1,-2,-1,0]},
 'N5':{'paper-B':[0,0,1,0,0],'paper-C':[0,0,-1,0,0]},
 'R4':{'paper-B':[0,1,2,1,0],'paper-C':[0,-1,None,-1,0]},
}
KEY={'K3':'baseline','P8':'improves','N5':'regresses','R4':'missing'}
# (epoch, sequence, available candidate, arrival-age, baseline)
EVENTS=[(1,0,1,1,0),(1,1,2,3,1),(1,0,2,0,0),(1,2,2,0,1),
        (2,0,2,0,1),(2,1,4,0,1),(2,2,None,0,None),
        (1,3,1,0,0),(3,0,1,0,0)]

def seal(d):
    return sha256(json.dumps(d,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def blind(packet,target,train):
    if set(train)&set(target) or any(v.keys()!=target.keys() for v in packet.values()):
        raise ValueError('group identity')
    if any(len(v[s])!=len(y) for v in packet.values() for s,y in target.items()):
        raise ValueError('length')
    ready={s:[i for i in range(len(y)) if all(v[s][i] is not None for v in packet.values())]
           for s,y in target.items()}
    rows={}
    for k,v in packet.items():
        rows[k]={s:dict(planned=len(y),scored=len(ready[s]),
                        own=sum(z is not None for z in v[s]),
                        sum_abs=sum(abs(v[s][i]-y[i]) for i in ready[s]))
                 for s,y in target.items()}
    return dict(common=ready,scores=rows)

def compare_pairs(packet,target):
    out={}
    for k,v in packet.items():
        if k=='K3': continue
        rec={}
        for s,y in target.items():
            base=packet['K3'][s]
            valid=[i for i in range(len(y)) if base[i] is not None and v[s][i] is not None]
            rec[s]=dict(valid=valid,planned=len(y),
                baseline_abs=sum(abs(base[i]-y[i]) for i in valid),
                candidate_abs=sum(abs(v[s][i]-y[i]) for i in valid))
        out[KEY[k]]=rec
    return out

def choose(pairs):
    return {name:'keep_baseline_missing' if any(len(r['valid'])!=r['planned'] for r in v.values())
            else 'candidate_paper_only' if all(r['candidate_abs']<=r['baseline_abs'] for r in v.values())
            and sum(r['candidate_abs'] for r in v.values())<sum(r['baseline_abs'] for r in v.values())
            else 'keep_baseline_no_gain'
            for name,v in pairs.items()}

def replay():
    epoch=0
    last=-1
    locked=False
    out=[]
    for e,i,x,age,b in EVENTS:
        if e<epoch or (e==epoch and i<=last):
            out.append(dict(epoch=e,slot=i,value=None,route='reject_old',latched=locked))
            continue
        if e>epoch:
            epoch=e; last=-1; locked=False
        last=i
        if not locked and x is not None and -2<=x<=2 and age<=2:
            result=x; route='candidate'
        else:
            locked=True
            result=b if b is not None and -2<=b<=2 else None
            route='baseline' if result is not None else 'no_output'
        out.append(dict(epoch=e,slot=i,value=result,route=route,latched=locked))
    return out

def run():
    stage1=blind(PACKET,TARGET,FIT)
    pairs=compare_pairs(PACKET,TARGET)
    return dict(lesson='BF080',synthetic=True,human_test=False,hardware_run=False,train_groups=FIT,
                blind_packet=dict(codes=PACKET,target=TARGET),stage1=stage1,stage1_sha256=seal(stage1),
                reveal=KEY,pair_audit=pairs,decisions=choose(pairs),fallback_events=EVENTS,fallback=replay(),
                receipt='offline_candidate_only')

def main():
    p=ArgumentParser();p.add_argument('--new-dir',type=Path);dest=p.parse_args().new_dir
    s=json.dumps(run(),sort_keys=True,indent=2)+'\n'
    if dest:
        dest.mkdir();(dest/'report.json').write_text(s,encoding='utf-8')
    else: print(s,end='')
if __name__=='__main__':main()
