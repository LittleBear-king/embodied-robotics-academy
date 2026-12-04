"""Paper ownership graph and toy event ledger. Does not run ROS or any device."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json

RANK={'intent':0,'trajectory':1,'execution':2,'probe':2,'observation':3,'diagnostic':4}
PORT={
 'proposal':('intent',('trajectory',)),
 'reference':('trajectory',('execution','diagnostic')),
 'receipt':('execution',('diagnostic',)),
 'sample':('probe',('observation',)),
 'observed':('observation',('diagnostic',)),
 'status':('diagnostic',()),
}
BASE=[(port,src,dst) for port,(src,dsts) in PORT.items() for dst in dsts]
DECL=[(name,src) for name,(src,_) in PORT.items()]
CASES=[
 ('clean',DECL,BASE),
 ('second_owner',DECL+[('reference','intent')],BASE),
 ('intent_shortcut',DECL,BASE+[('proposal','intent','execution')]),
 ('rewired_receipt',DECL,BASE+[('receipt','execution','observation')]),
 ('diagnostic_loop',DECL,BASE+[('status','diagnostic','trajectory')]),
 ('missing_sample_edge',DECL,[b for b in BASE if b[0]!='sample']),
 ('spoofed_observed',DECL,[e if e[0]!='observed' else ('observed','execution','diagnostic') for e in BASE]),
 ('duplicated_edge',DECL,BASE+[BASE[0]]),
]
EVENTS=[
 ('reference','trajectory',4,0,2),('receipt','execution',4,0,2),('observed','observation',4,0,1),
 ('reference','trajectory',4,1,3),('receipt','execution',4,1,3),('observed','execution',4,1,3),
 ('observed','observation',3,1,3),
 ('reference','trajectory',4,2,4),('observed','observation',4,2,4),
 ('observed','observation',4,0,9),
]

def graph(decl,edges):
    errors=[]
    if Counter(d for d,_ in decl)!=Counter(PORT.keys()): errors.append('writer_count')
    if any(t not in PORT or PORT[t][0]!=n for t,n in decl):errors.append('writer_identity')
    if any(RANK[src]>=RANK[dst] for _,src,dst in edges):errors.append('non_forward')
    if set(edges)-set(BASE):errors.append('unexpected_edge')
    if set(BASE)-set(edges):errors.append('missing_edge')
    if len(set(edges))!=len(edges):errors.append('duplicate_edge')
    return errors

def replay(events):
    accept={}
    verdicts=[]
    for port,src,generation,slot,v in events:
        key=port,generation,slot
        if src!=PORT[port][0]: result='wrong_producer'
        elif generation!=4: result='wrong_generation'
        elif key in accept: result='duplicate'
        else:
            accept[key]=v
            result='saved'
        verdicts.append(result)
    out=[]
    for slot in range(3):
        ref,ack,obs=(accept.get((port,4,slot)) for port in ('reference','receipt','observed'))
        out.append(dict(slot=slot,reference=ref,receipt=ack,observed=obs,
                        residual=None if obs is None or ref is None else obs-ref))
    return dict(event_verdicts=verdicts,diagnosis=out)

def main():
    p=ArgumentParser();p.add_argument('--new-dir',type=Path);d=p.parse_args().new_dir
    r=dict(lesson='BF081',synthetic=True,ros_executed=False,ranks=RANK,owners=DECL,edges=BASE,
           checks={n:graph(decl,edges) for n,decl,edges in CASES},events=EVENTS,replay=replay(EVENTS))
    s=json.dumps(r,indent=2,sort_keys=True)+'\n'
    if d:
        d.mkdir();(d/'report.json').write_text(s,encoding='utf-8')
    else: print(s,end='')
if __name__=='__main__':main()
