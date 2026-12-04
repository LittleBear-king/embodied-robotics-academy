"""Exact, purely offline enumeration of bootstrap designs."""
from collections import Counter
from fractions import Fraction as F
from itertools import product
import json


def mean(values):
    return F(sum(values),len(values))


def draws(items):
    if not items:
        raise ValueError("empty resampling stratum")
    return product(items, repeat=len(items))


def law(samples):
    counts = Counter(samples)
    total = sum(counts.values())
    if not total:
        raise ValueError("empty bootstrap law")
    return {x:F(n,total) for x,n in sorted(counts.items())}


def quantile(dist, p):
    if not dist or not 0 < p <= 1:
        raise ValueError("need a nonempty law and 0 < p <= 1")
    cumul = F(0)
    for value,mass in sorted(dist.items()):
        cumul += mass
        if cumul >= p:
            return value
    raise ValueError("law has missing probability mass")


def summarize(dist):
    mu = sum((x*p for x,p in dist.items()), F(0))
    var = sum(((x-mu)**2*p for x,p in dist.items()), F(0))
    return {"mean":str(mu), "variance":str(var),
            "p10_p90":[str(quantile(dist,p)) for p in (F(1,10),F(9,10))],
            "support":{str(x):str(p) for x,p in dist.items()}}


def groups_mean(groups):
    if not groups or any(not g for g in groups):
        raise ValueError("each group must be complete")
    return law(mean(tuple(mean(g) for g in selected)) for selected in draws(groups))


def paired_mean(a,b,paired):
    if len(a) != len(b) or not a:
        raise ValueError("the synthetic comparison requires complete matched lists")
    if paired:
        return law(mean(tuple(y-x for x,y in picked)) for picked in draws(tuple(zip(a,b))))
    return law(mean(ys)-mean(xs) for xs in draws(a) for ys in draws(b))


def fixed_task_mean(tasks):
    if not tasks or any(not task for task in tasks):
        raise ValueError("fixed task strata must not be empty")
    return law(mean(tuple(mean(s) for s in selected))
               for selected in product(*(draws(task) for task in tasks)))


def two_stage_task_mean(tasks):
    if not tasks or any(not task or len(task)!=len(tasks[0]) for task in tasks):
        raise ValueError("this unweighted path counter requires equal nonzero inner sizes")
    return law(mean(tuple(mean(s) for s in selected))
               for outer in draws(tasks)
               for selected in product(*(draws(task) for task in outer)))


def quarter_mean_four(scores):
    if len(scores)!=4:
        raise ValueError("this exact exercise uses four cells")
    order=sorted(scores)
    return F(order[1]+order[2],2)


def stratified_paired_iqm(blocks, separate_marginals):
    if len(blocks)!=2 or any(len(s)!=2 for s in blocks):
        raise ValueError("this exact exercise uses two runs in each of two strata")
    statistic = (lambda a,b: quarter_mean_four(b)-quarter_mean_four(a)) if separate_marginals else (
        lambda a,b: quarter_mean_four(tuple(y-x for x,y in zip(a,b))))
    return law(statistic(*zip(*(x+y))) for x,y in product(*(draws(s) for s in blocks)))


def report():
    first,second = (0,10),(1,11)
    repeated = ((0,0,0,0),(8,8,8,8))
    tasks = ((0,2),(6,10))
    pairs = (((0,1),(4,1)),((5,7),(8,20)))
    return {key:summarize(d) for key,d in {
        "matched_common":paired_mean(first,second,True),
        "unmatched_common":paired_mean(first,second,False),
        "matched_opposed":paired_mean(first,(10,0),True),
        "unmatched_opposed":paired_mean(first,(10,0),False),
        "runs_whole":groups_mean(repeated),
        "rows_wrong":law(mean(s) for s in product((0,8),repeat=8)),
        "fixed_tasks":fixed_task_mean(tasks),
        "task_superpopulation":two_stage_task_mean(tasks),
        "stratified_marginal_iqm_delta":stratified_paired_iqm(pairs,True),
        "stratified_iqm_of_paired_delta":stratified_paired_iqm(pairs,False),
    }.items()}


if __name__=="__main__":
    print(json.dumps(report(),ensure_ascii=False,sort_keys=True))
