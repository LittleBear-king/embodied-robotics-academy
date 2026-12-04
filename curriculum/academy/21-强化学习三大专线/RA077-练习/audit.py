"""Synthetic exact tail accounting; nothing read or measured remotely."""
from fractions import Fraction as F
import json


def atoms(weighted):
    v=tuple((F(x),F(p)) for x,p in weighted)
    if not v or any(p<=0 for _,p in v) or sum(p for _,p in v)!=1:
        raise ValueError("use positive finite atom weights summing to one")
    return v


def uniform(xs):
    if not xs:
        raise ValueError("empty sample")
    return tuple((x,F(1,len(xs))) for x in xs)


def expected_shortfall(weighted,tail):
    tail=F(tail)
    if not 0<tail<=1:
        raise ValueError("tail mass must be in (0,1]")
    left,total=tail,F(0)
    for x,p in sorted(atoms(weighted),reverse=True):
        take=min(left,p)
        total+=take*x
        left-=take
        if left==0:
            return total/tail
    raise ValueError("incomplete tail account")


def threshold_probability(weighted,tau,inclusive=False):
    return sum((p for x,p in atoms(weighted) if x>tau or (inclusive and x==tau)),F(0))


def conditional_expected(weighted,tau,inclusive):
    v=atoms(weighted)
    num=sum((x*p for x,p in v if x>tau or (inclusive and x==tau)),F(0))
    den=threshold_probability(v,tau,inclusive)
    if den==0:
        raise ValueError("no conditioning mass")
    return num/den


def fixed_slot_bounds(xs,lo,hi,tau,tail):
    lo,hi=F(lo),F(hi)
    if not xs or lo>hi or any(x is not None and not lo<=x<=hi for x in xs):
        raise ValueError("need ordered support covering every observed loss")
    lower=uniform([lo if x is None else x for x in xs])
    upper=uniform([hi if x is None else x for x in xs])
    return ((threshold_probability(lower,tau),threshold_probability(upper,tau)),
            (expected_shortfall(lower,tail),expected_shortfall(upper,tail)))


def mixture_bounds(groups):
    g=tuple((F(w),F(lo),F(hi)) for w,lo,hi in groups)
    if not g or any(w<=0 or not 0<=lo<=hi<=1 for w,lo,hi in g) or sum(w for w,_,_ in g)!=1:
        raise ValueError("need frozen positive task masses and probability bounds")
    return (sum(w*lo for w,lo,_ in g),sum(w*hi for w,_,hi in g))


def minimum_zero_trials(target,alpha):
    p,a=F(target),F(alpha)
    if not 0<p<1 or not 0<a<1:
        raise ValueError("strictly interior target and error probability required")
    survival,n=F(1),0
    while survival>a:
        survival*=1-p
        n+=1
    return n


def demo():
    aa,bb=uniform([1]*8),uniform([0]*7+[6])
    v=((0,F(7,10)),(4,F(1,5)),(12,F(1,10)))
    f=F(1,4)
    prob,sev=fixed_slot_bounds([0,4,None,3,None,0,0,0],0,10,3,f)
    codec=lambda z: [str(x) for x in z]
    return {
        "baseline_candidate_means":codec(sum(x*p for x,p in a) for a in (aa,bb)),
        "baseline_candidate_p_gt_2":codec(threshold_probability(a,2) for a in (aa,bb)),
        "baseline_candidate_es_tail_quarter":codec(expected_shortfall(a,f) for a in (aa,bb)),
        "atom_split_es_vs_ge_vs_gt":codec((expected_shortfall(v,f),conditional_expected(v,4,True),conditional_expected(v,4,False))),
        "missing_probability_bounds":codec(prob),
        "missing_tail_bounds":codec(sev),
        "deployment_planned_rates":codec(mixture_bounds([(F(9,10),0,0),(F(1,10),F(1,2),F(1,2))])),
        "deployment_if_hard_stratum_unseen":codec(mixture_bounds([(F(9,10),0,0),(F(1,10),0,1)])),
        "zero_failures_n_p01_alpha05":minimum_zero_trials(F(1,100),F(1,20)),
        "scope":"synthetic exact arithmetic; no physical, simulator, network or service evaluation",
    }


if __name__=="__main__":
    print(json.dumps(demo(),ensure_ascii=False,sort_keys=True))
