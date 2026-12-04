"""Offline binary intercept-only language-model surrogate. Python 3 stdlib."""
from fractions import Fraction as Q
import json
import math
MASK = -100
A = [MASK, 1, MASK]
B = [MASK, 1, 0, 0, 0, MASK]

def targets(row):
    out = []
    for v in row:
        if type(v) is not int or v not in (0, 1, MASK):
            raise ValueError("invalid label")
        if v != MASK:
            out.append(v)
    return out

def ledger(row):
    y = targets(row)
    return len(y), sum(y), sum((Q(1, 2) - v for v in y), Q())

def combine(rows):
    entries = [ledger(row) for row in rows]
    n = sum(x[0] for x in entries)
    if n == 0:
        raise ValueError("no supervised target")
    return sum((x[2] for x in entries), Q()) / n

def naive(rows):
    entries = [ledger(row) for row in rows]
    if not entries or any(n == 0 for n, _, _ in entries):
        raise ValueError("undefined micro mean")
    return sum((s/n for n,_,s in entries), Q()) / len(entries)

def objective(rows, w):
    y = [v for row in rows for v in targets(row)]
    if not y:
        raise ValueError("no supervised target")
    return sum(max(w,0) + math.log1p(math.exp(-abs(w))) - v*w for v in y) / len(y)

def fake_mean_reducer(shards):
    # Each shard receives a LIST of microbatches, not one flat list.
    sums = [sum((ledger(row)[2] for row in shard), Q()) for shard in shards]
    n = sum(ledger(row)[0] for shard in shards for row in shard)
    if not n or not shards:
        raise ValueError("no supervised target")
    world = len(sums)
    local = [world*s/n for s in sums]
    return sum(local,Q())/world

def shifted(doc, keep):
    if len(doc) != len(keep):
        raise ValueError("mismatched metadata")
    if not all(type(v) is bool for v in keep) or not all(type(v) is int and v in (0,1) for v in doc):
        raise ValueError("bad synthetic document")
    return [doc[i] if keep[i] else MASK for i in range(1,len(doc))]

def report():
    rows=[A,B]; correct=combine(rows); wrong=naive(rows)
    return {"n":5,"positive":2,"g_global":str(correct),"g_mean_of_means":str(wrong),
            "global_loss_at_zero":round(objective(rows,0),9),
            "loss_after_global_sgd_eta_1":round(objective(rows,-float(correct)),9),
            "loss_after_naive_sgd_eta_1":round(objective(rows,-float(wrong)),9),
            "after_split_global":str(combine([A,B[:3],B[3:]])),
            "after_split_naive":str(naive([A,B[:3],B[3:]])),
            "fake_mean_reducer_3_ranks":str(fake_mean_reducer([rows[:1],rows[1:],[[]]]))}
if __name__ == '__main__':
    print(json.dumps(report(),sort_keys=True,indent=2))
