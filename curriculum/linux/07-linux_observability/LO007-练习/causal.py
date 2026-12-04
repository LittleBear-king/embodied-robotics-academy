"""Synthetic counterfactual completions and controlled offline demonstration."""
import itertools
import json
import sys
from dataclasses import dataclass, replace
from fractions import Fraction as F

CTX=("synthetic-queue","epoch-4","receiver-adopted","frozen-toy-input")
# Each row belongs to a distinct unit. flag==1 is an undesirable measured result.
FIXTURE=(("light",0,(1,0,0,0,0,0)),("light",1,(0,0)),
         ("detail",0,(1,1)),("detail",1,(1,1,1,1,0,0)))
GROUPS=("light","detail")
ORDERS=("AB","BA")

@dataclass(frozen=True)
class Row:
    uid:str
    layer:str
    given:int
    flag:int
    context:tuple

@dataclass(frozen=True)
class Trial:
    layer:str
    order:str
    pos:int
    intended:str
    effective:str
    flag:int
    context:tuple
    work:str
    zero_baseline:str

class Bad(ValueError):
    pass

def need(yes,why):
    if not yes:
        raise Bad(why)

def rows():
    return tuple(Row(f"{g}/{a}/{i}",g,a,y,CTX)
                 for g,a,ys in FIXTURE for i,y in enumerate(ys))

OBS=rows()

def binary(x):
    return type(x) is int and x in (0,1)

def observe(data):
    seen=set()
    cells={(g,a):[] for g,a,_ in FIXTURE}
    for r in data:
        need(r.context==CTX,"row-context")
        need(r.layer in GROUPS and binary(r.given),"cell")
        need(binary(r.flag),"flag")
        need(type(r.uid) is str and r.uid and r.uid not in seen,"identity")
        seen.add(r.uid)
        cells[r.layer,r.given].append(r.flag)
    need(seen=={r.uid for r in OBS},"coverage")
    need(all(len(cells[g,a])==len(ys) for g,a,ys in FIXTURE),"cell-coverage")
    per={f"{g}/{a}":{"count":len(values),"flag":sum(values),
                    "share":str(F(sum(values),len(values)))}
         for (g,a),values in cells.items()}
    pooled=[sum((cells[g,a] for g in GROUPS),[]) for a in range(2)]
    ratio=[F(sum(x),len(x)) for x in pooled]
    std=[sum((F(sum(cells[g,a]),len(cells[g,a])) for g in GROUPS),F(0))/2 for a in range(2)]
    return {"strata":per,"pooled_shares":[str(x) for x in ratio],
            "observed_pool_diff":str(ratio[1]-ratio[0]),
            "equal_stratum_assumption_only":[str(x) for x in std],
            "equal_stratum_diff":str(std[1]-std[0])}

def potential(data,missing):
    need(len(data)==len(missing),"potential-size")
    need(all(binary(y) for y in missing),"potential-bit")
    pairs=[(r.flag,u) if r.given==0 else (u,r.flag) for r,u in zip(data,missing)]
    seen=tuple(replace(r,flag=pair[r.given]) for r,pair in zip(data,pairs))
    need(seen==data,"projection")
    return F(sum(x[1]-x[0] for x in pairs),len(pairs))

def assignments():
    stages={
        ("light","AB"):(0,0), ("light","BA"):(0,1),
        ("detail","AB"):(1,1),("detail","BA"):(0,1),
    }
    return tuple(Trial(g,seq,p,a,a,stages[g,seq][p],CTX,g+"-fixed","known-zero")
                 for g in GROUPS for seq in ORDERS for p,a in enumerate(seq))

TRIALS=assignments()

def trial_report(data):
    seen={}
    for t in data:
        need(t.context==CTX,"trial-context")
        need(t.layer in GROUPS and t.order in ORDERS and binary(t.pos),"trial-id")
        k=(t.layer,t.order,t.pos)
        need(k not in seen,"trial-duplicate")
        need(t.intended==t.order[t.pos],"assignment")
        need(t.effective==t.intended,"effective")
        need(t.work==t.layer+"-fixed","workload")
        need(t.zero_baseline=="known-zero","baseline")
        need(binary(t.flag),"trial-flag")
        seen[k]=t
    need(len(seen)==8,"trial-coverage")
    result={}
    for g,seq in itertools.product(GROUPS,ORDERS):
        pos={t.intended:t.flag for t in (seen[g,seq,0],seen[g,seq,1])}
        result[f"{g}/{seq}"]={"A":pos["A"],"B":pos["B"],"delta":pos["B"]-pos["A"]}
    return {"pairs":result,"mean_pair_gap":str(F(sum(v["delta"] for v in result.values()),4)),
            "scope":"paper-controlled-contrast-only","randomized_in_real_life":False}

def report():
    association=observe(OBS)
    zero=potential(OBS,tuple(r.flag for r in OBS))
    best=potential(OBS,tuple(1 if r.given else 0 for r in OBS))
    worst=potential(OBS,tuple(0 if r.given else 1 for r in OBS))
    histogram={}
    # Every missing potential outcome can be freely completed as 0 or 1.
    for bits in itertools.product((0,1),repeat=len(OBS)):
        y=potential(OBS,bits)
        histogram[y]=histogram.get(y,0)+1
    need(min(histogram)==best and max(histogram)==worst,"extent")
    need(sum(histogram.values())==65536 and len(histogram)==17,"completion-grid")
    c=trial_report(TRIALS)
    need(c["mean_pair_gap"]=="-1/2","controlled-result")
    need(c==trial_report(tuple(reversed(TRIALS))),"trial-reorder")
    need(association==observe(tuple(reversed(OBS))),"rows-reorder")
    def obs(**kw):
        return (replace(OBS[0],**kw),)+OBS[1:]
    def trial(**kw):
        return (replace(TRIALS[0],**kw),)+TRIALS[1:]
    checks=(
        ("row-context",lambda:observe(obs(context=("other",)))),
        ("cell",lambda:observe(obs(given=True))),
        ("flag",lambda:observe(obs(flag=2))),
        ("identity",lambda:observe(obs(uid=OBS[1].uid))),
        ("coverage",lambda:observe(OBS[:-1])),
        ("cell-coverage",lambda:observe(obs(given=1))),
        ("potential-size",lambda:potential(OBS,(0,))),
        ("potential-bit",lambda:potential(OBS,(True,)*16)),
        ("trial-context",lambda:trial_report(trial(context=("other",)))),
        ("trial-id",lambda:trial_report(trial(order="AA"))),
        ("trial-duplicate",lambda:trial_report(TRIALS+(TRIALS[0],))),
        ("assignment",lambda:trial_report(trial(intended="B"))),
        ("effective",lambda:trial_report(trial(effective="B"))),
        ("workload",lambda:trial_report(trial(work="switched"))),
        ("baseline",lambda:trial_report(trial(zero_baseline="unobserved"))),
        ("trial-flag",lambda:trial_report(trial(flag=None))),
        ("trial-coverage",lambda:trial_report(TRIALS[:-1])),
    )
    negatives=[]
    for code,task in checks:
        try:
            task()
        except Bad as e:
            need(str(e)==code,"unexpected-rejection")
            negatives.append(code)
        else:
            raise Bad("bad-accepted")
    return {"schema":"lo007.causal.v1","association":association,
            "incompatible_causal_completions_with_same_observation":
             {"zero":str(zero),"lower":str(best),"higher":str(worst)},
            "completions":sum(histogram.values()),
            "completion_histogram":{str(k):v for k,v in sorted(histogram.items())},
            "controlled":c,"negative_cases":negatives}

if __name__=="__main__":
    if sys.argv[1:]!=["--report"]:
        raise SystemExit("usage: causal.py --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
