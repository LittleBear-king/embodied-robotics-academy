"""Exact synthetic sample-selection and behavior-policy contrasts."""
from collections import Counter
from fractions import Fraction as F
import json


def mean(values):
    v=tuple(map(F,values))
    if not v:
        raise ValueError("mean needs explicit observed mass")
    return sum(v)/len(v)


def completions(workers,horizon,descending_tie=False):
    """workers: (id, period, task value), back-to-back pure toy completions."""
    if horizon<0 or len({w for w,_,_ in workers})!=len(workers):
        raise ValueError("invalid time or duplicate worker")
    rows=[]
    for w,p,v in workers:
        if type(p) is not int or p<=0:
            raise ValueError("toy worker period must be a positive integer")
        for n in range(1,horizon//p+1):
            rows.append((p*n,w,n,F(v)))
    rows.sort(key=lambda x:x[1],reverse=descending_tie)
    return sorted(rows,key=lambda x:x[0])


def history_mean(rows):
    return mean(row[3] for row in rows)


def observed_mixture(rows):
    if not rows:
        raise ValueError("no completed units")
    counter=Counter(w for _,w,_,_ in rows)
    return {w:F(n,len(rows)) for w,n in sorted(counter.items())}


def return_summaries(episodes):
    if not episodes or any(not e for e in episodes):
        raise ValueError("task trajectories must have positive length")
    return mean(sum(e) for e in episodes),mean(x for e in episodes for x in e),mean(mean(e) for e in episodes)


def measure_moments(groups):
    """Each group is (original task weight, collector task weight, old p, target p, outcome1)."""
    g=tuple(tuple(map(F,item)) for item in groups)
    if (not g or sum(w for w,_,_,_,_ in g)!=1 or sum(q for _,q,_,_,_ in g)!=1 or
        any(not(0<w<=1 and 0<=q<=1 and 0<=m<=1 and 0<=p<=1) for w,q,m,p,_ in g)):
        raise ValueError("invalid probability model")
    if any(w and not q for w,q,_,_,_ in g):
        raise ValueError("target task has zero collector support")
    if any(w and ((p and not m) or (p<1 and m==1)) for w,_,m,p,_ in g):
        raise ValueError("target action has zero behavior support")
    raw=task_only=action_only=both=F(0)
    for w,q,m,p,y in g:
        if q:
            for k,pmu,ppi in ((0,1-m,1-p),(1,m,p)):
                reward=y if k else F(0)
                if not pmu:
                    continue
                raw+=q*pmu*reward
                task_only+=q*pmu*(w/q)*reward
                action_only+=q*pmu*(ppi/pmu)*reward
                both+=q*pmu*(w/q)*(ppi/pmu)*reward
    return raw,task_only,action_only,both


def single_draw_estimators(values,inclusion):
    v,p=tuple(map(F,values)),tuple(map(F,inclusion))
    if not v or len(v)!=len(p) or any(x<=0 for x in p) or sum(p)!=1:
        raise ValueError("need positive selection probability for every slot")
    n=len(v)
    ht=[x/(n*q) for x,q in zip(v,p)]
    mu=sum(q*x for x,q in zip(ht,p))
    sample_mean=sum(q*x for x,q in zip(v,p))
    var=sum(q*(x-mu)**2 for x,q in zip(ht,p))
    return mu,sample_mean,var


def missing_target_bounds(group):
    entries=tuple((F(w),F(lo),F(hi)) for w,lo,hi in group)
    if not entries or sum(w for w,_,_ in entries)!=1 or any(w<0 or lo>hi for w,lo,hi in entries):
        raise ValueError("invalid finite bounds")
    return sum(w*lo for w,lo,_ in entries),sum(w*hi for w,_,hi in entries)


def demo():
    workers=(("fast",1,8),("slow",3,2))
    normal=completions(workers,6)
    other=completions(workers,6,True)
    groups=((F(1,2),F(3,4),F(1,4),F(3,4),1),
            (F(1,2),F(1,4),F(3,4),F(1,2),1))
    text=lambda xs:list(map(str,xs))
    return {
        "scheduled_target_vs_wall_mean":text((mean((8,2)),history_mean(normal))),
        "wall_mixture":{k:str(v) for k,v in observed_mixture(normal).items()},
        "first_three_tie_order":text((history_mean(normal[:3]),history_mean(other[:3]))),
        "return_transition_equal_episode_step":text(return_summaries(((8,),(0,0,0,2)))),
        "policy_and_task_correction_raw_task_action_joint":text(measure_moments(groups)),
        "one_inclusion_HT_naive_variance":text(single_draw_estimators((0,10),(F(3,4),F(1,4)))),
        "slow_unseen_fixed_target":text(missing_target_bounds(((F(1,2),8,8),(F(1,2),0,10)))),
        "scope":"pure rational offline examples, no workers, simulator, devices or external service",
    }


if __name__=="__main__":
    print(json.dumps(demo(),ensure_ascii=False,sort_keys=True))
