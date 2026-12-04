"""Synthetic constrained-action backups. No device interfaces."""
from fractions import Fraction as F

GRAPH={'s':{'wait':(1,'t'),'proceed':(0,'p'),'jump':(9,'t')},
       'p':{'safe':(4,'t'),'boost':(20,'t')},'t':{}}
MASK={'s':frozenset({'wait','proceed'}),'p':frozenset({'safe'}),'t':frozenset()}
GAMMA=F(1,2)

def plan(graph,mask,h):
    if set(graph)!=set(mask) or h<0: raise ValueError('domain')
    for s,rules in graph.items():
        if not mask[s] <= rules.keys(): raise ValueError('unknown action')
        if rules and not mask[s]: raise ValueError('no admissible actions')
        if any(n not in graph for _,n in rules.values()): raise ValueError('transition')
    v=dict.fromkeys(graph,F()); policy={}
    for _ in range(h):
        nxt={}
        for s,rules in graph.items():
            qs={a:r+GAMMA*v[n] for a,(r,n) in rules.items() if a in mask[s]}
            policy[s]=max(qs,key=qs.get) if qs else None
            nxt[s]=max(qs.values(),default=F())
        v=nxt
    return v,policy

def main():
    v,p=plan(GRAPH,MASK,2)
    assert (v,p)==({'s':2,'p':4,'t':0},{'s':'proceed','p':'safe','t':None})
    all_v,all_p=plan(GRAPH,{s:frozenset(a) for s,a in GRAPH.items()},2)
    assert all_v=={"s":10,"p":20,"t":0} and all_p["s"]=="proceed" and all_p["p"]=="boost"
    assert plan(GRAPH,{**MASK,'p':frozenset({'safe','boost'})},2)[0]['s']==10
    assert plan(GRAPH,{**MASK,'s':frozenset({'wait'})},2)[1]['s']=='wait'
    for m,why in [({**MASK,'p':frozenset()},'no admissible actions'),
                  ({**MASK,'p':frozenset({'mistyped'})},'unknown action'),
                  ({'s':MASK['s'],'p':MASK['p']},'domain')]:
        try: plan(GRAPH,m,2)
        except ValueError as e: assert str(e)==why
        else: raise AssertionError(why)
    print('masked S/P=2/4; future-mask omission S=10; tightened S chooses wait; unknown/empty/schema reject')
if __name__=='__main__': main()
