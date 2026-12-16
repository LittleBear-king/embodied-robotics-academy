import csv
import json

from pathlib import Path

CUT=50


def load():
    with Path(__file__).with_name('roster.csv').open(newline='',encoding='utf-8') as f:
        src=list(csv.reader(f))
    if not src or src[0]!=['unit','batch','role','epoch','eligible']:
        raise ValueError('frozen roster schema')
    plans=[(n,b,r,int(e),int(k)) for n,b,r,e,k in src[1:]]
    if not plans or len(plans)!=len({p[0] for p in plans}) or any(k not in (0,1) or r not in ('candidate','control')
                                                    for _,_,r,_,k in plans):
        raise ValueError('frozen roster identity')
    return plans


def std(plans, obs):
    keys={}
    for n,e,t,o in obs:
        if t<=CUT:
            keys.setdefault((n,e),set()).add(o)
    result={}
    for n,b,r,e,k in plans:
        s=keys.get((n,e),set())
        result[n]='conflict' if len(s)>1 else 'missing' if not s else next(iter(s))
    return result


def scan(plans, obs):
    result = {}
    for key, _, _, epoch, _ in plans:
        matched = [o for name,e,t,o in obs if name == key and e == epoch and t <= CUT]
        flags = ("bad" in matched, "ok" in matched)
        result[key] = {(True,True): "conflict", (True,False): "bad",
                       (False,True): "ok", (False,False): "missing"}[flags]
    return result


def review(plans, observed, paper_scope, definitions_aligned, second_read_present):
    if not paper_scope or any(k!=1 for _,_,_,_,k in plans):
        return 'hold-scope'
    if not plans or any(sum(b==q and r==s for _,b,r,_,_ in plans)!=2
           for q in {b for _,b,_,_,_ in plans} for s in ('candidate','control')):
        return 'hold-cohort'
    if (set(observed) != {n for n,_,_,_,_ in plans} or
            any(s not in ('ok','bad','missing') for s in observed.values())):
        return 'hold-data-integrity'
    if any(observed[n]=='missing' for n,_,_,_,_ in plans):
        return 'hold-observation'
    candidate_bad=sum(observed[n]=='bad' for n,_,r,_,_ in plans if r=='candidate')
    control_bad=sum(observed[n]=='bad' for n,_,r,_,_ in plans if r=='control')
    if candidate_bad<=control_bad:
        return 'continue-paper-review'
    if not definitions_aligned:
        return 'hold-compatibility'
    if not second_read_present:
        return 'await-second-paper-read'
    return 'paper-evidence-packet'


def need(ok,label):
    if not ok:
        raise RuntimeError(label)


def main():
    plans=load()
    clean=[(n,e,CUT,'ok') for n,_,_,e,_ in plans]
    clean += [('b1',8,CUT+1,'bad'),('a1',3,CUT,'bad')]
    dropped=[r for r in clean if not r[0].startswith('b')]
    adverse=[(*r[:3],'bad') if r[0]=='b1' and r[2]==CUT else r for r in clean]
    conflict=clean+[('a1',4,CUT,'bad')]
    cases={
        'clean':(plans,clean,True,True,True),
        'lost_row_B':(plans,dropped,True,True,True),
        'conflict':(plans,conflict,True,True,True),
        'out_of_paper_scope':(plans,clean,False,True,True),
        'uneven_cohort':(plans[:-1],clean,True,True,True),
        'adverse_incompatible':(plans,adverse,True,False,True),
        'adverse_no_second_read':(plans,adverse,True,True,False),
        'adverse_evidence_complete':(plans,adverse,True,True,True),
    }
    expected={
        'clean':'continue-paper-review','lost_row_B':'hold-observation','conflict':'hold-data-integrity',
        'out_of_paper_scope':'hold-scope','uneven_cohort':'hold-cohort','adverse_incompatible':'hold-compatibility',
        'adverse_no_second_read':'await-second-paper-read','adverse_evidence_complete':'paper-evidence-packet'}
    out={}
    for name,(p,rs,per,compat,approve) in cases.items():
        need(all(o in ('ok','bad') for _,_,_,o in rs),'fixture vocabulary')
        paper=std(p,rs)
        need(paper==scan(p,rs)==scan(p,rs[::-1]+rs),'multiple readbacks')
        out[name]={'status':review(p,paper,per,compat,approve),
                   'planned':len(p),'missing':sorted(n for n,v in paper.items() if v=='missing')}
    need({i:v['status'] for i,v in out.items()}==expected,'eight hand rubrics')
    need(out['lost_row_B']['missing']==['b1','b2','b3','b4'],'no denominator shrink')
    no_reads = std(plans,[])
    need(no_reads == scan(plans,[]) == {n:"missing" for n, *_ in plans},
         "empty observations retain frozen roster")
    only_rejected = [("a1",3,CUT,"bad"), ("b1",8,CUT+1,"bad")]
    need(std(plans,only_rejected) == scan(plans,only_rejected) == no_reads,
         "rejected records are not observations")
    need(review(plans,{"outside": "ok"},True,True,True) == "hold-data-integrity",
         "observed key domain is the frozen roster")
    need(review([],{},True,True,True) == "hold-cohort", "empty plan cannot pass")
    print(json.dumps({'synthetic':True,'execution_connected':False,'actual_recovery_or_release':False,
                      'frozen_cut':CUT,'cases':out},sort_keys=True))


if __name__=='__main__':
    main()
