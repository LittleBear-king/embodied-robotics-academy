"""DH082: offline imitation of invented paper labels only."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product
import numpy as np


@dataclass(frozen=True)
class Card:
    id: str
    root: str
    x: int
    y: int
    post: int


def check(ok, why):
    if not ok:
        raise ValueError(why)


def verify_split(train, holdout, fields=("x",)):
    ids = set()
    for r in train + holdout:
        check(r.id not in ids, "duplicate id")
        ids.add(r.id)
        check(type(r.x) is int and 0 <= r.x < 3, "unknown outline")
        check(type(r.y) is int and r.y in (0,1), "label not binary int")
    check(fields == ("x",), "feature not available before choice")
    check({r.root for r in train}.isdisjoint(r.root for r in holdout),
          "source group overlaps")


def empirical(rows):
    check(bool(rows), "empty set")
    counters = defaultdict(Counter)
    for x,y in rows:
        counters[x][y] += 1
    models, errors, cost = {},0,F(0)
    for x, h in sorted(counters.items()):
        a,b = h[0],h[1]
        n = a+b
        q = F(b,n)
        models[x] = int(b>a), q
        errors += min(a,b)
        cost += n*q*(1-q)
    return models, errors, cost/len(rows)


def exhaustive(rows):
    data = np.asarray(rows,dtype=np.int64)
    widths = tuple(sorted(set(data[:,0].tolist())))
    errors = len(rows)+1
    for labels in product((0,1),repeat=len(widths)):
        table = dict(zip(widths,labels))
        assigned = np.array([table[int(x)] for x in data[:,0]])
        errors = min(errors,int((assigned != data[:,1]).sum()))
    optimum = F(0)
    for x in widths:
        y = data[:,1][data[:,0] == x]
        n = len(y)
        # Enumerate all grid values j/n separately from the mean formula.
        integers = np.arange(n+1,dtype=np.int64)[:,None] - n*y[None,:]
        best = int(np.min(np.sum(integers*integers,axis=1)))
        optimum += F(best,n*n)
    return errors,optimum/len(rows)


def score(model, rows):
    missed = 0
    errors = 0
    loss = F(0)
    for x,y in rows:
        if x not in model:
            missed += 1
            continue
        hard, q = model[x]
        errors += hard != y
        loss += (q-y)**2
    seen = len(rows)-missed
    return seen,missed,errors,loss/seen if seen else None


def score_oracle(model, rows):
    x = [x for x,_ in rows]
    y = [y for _,y in rows]
    valid = np.isin(np.asarray(x,dtype=np.int64), list(model))
    paired = [(model[xi], yi) for xi,yi,ok in zip(x,y,valid) if ok]
    n = int(valid.sum())
    if not n:
        return 0,len(rows),0,None
    wrong = int(np.count_nonzero([h!=y0 for (h,_),y0 in paired]))
    mean = sum((F((q.numerator-y0*q.denominator)**2, q.denominator**2)
                for (_,q),y0 in paired),F(0))/n
    return n,len(rows)-n,wrong,mean


def reject(train, holdout, msg, fields=("x",)):
    try:
        verify_split(train,holdout,fields)
    except ValueError as e:
        check(str(e) == msg, ("wrong diagnosis", str(e)))
    else:
        raise ValueError("bad split accepted")


def decide(model, rows, fee):
    costs, answered = F(0),0
    for x,y in rows:
        hard, q = model[x]
        if min(q,1-q) > fee:
            costs += fee
        else:
            costs += (hard != y)
            answered += 1
    return answered,costs/len(rows)


def main():
    rows = ((0,0),(0,0),(0,0),(0,1),(1,0),(1,1))
    good, hard, soft = empirical(rows)
    check((hard,soft) == (2,F(5,24)) and (hard,soft) == exhaustive(rows), "worked paper case")
    check(empirical(tuple((0,y) for _,y in rows))[2] == F(2,9), "constant score")
    base = [Card(f"T{i}",f"S{i}",x,y,y) for i,(x,y) in enumerate(rows)]
    holdout = [Card("J0","J0",0,1,1),Card("J1","J1",0,1,1),Card("U0","U0",2,0,0)]
    verify_split(base,holdout)
    fixture = tuple((r.x,r.y) for r in holdout)
    check(score(good,fixture) == score_oracle(good,fixture) == (2,1,2,F(9,16)),
          "frozen score on new labels, with unseen")
    check(empirical(fixture)[1:] == (0,F(0)), "oracle is not held predictor")
    check(empirical(tuple((2*r.x+r.post,r.y) for r in base))[1:] == (0,F(0)),
          "prohibited feature demonstrates cheating")
    reject(base,holdout,"feature not available before choice",("x","post"))
    reject(base,[Card("NEW","S0",0,0,0)],"source group overlaps")
    reject(base,[Card("T0","NEW",0,0,0)],"duplicate id")
    reject(base,[Card("NEW","NEW",0,True,0)],"label not binary int")
    check(decide(good,rows,F(1,4)) == (4,F(1,4)), "predeclared tie at abstention")
    check(score(good,((2,1),)) == (0,1,0,None), "no scored rows")
    cases = nrows = 0
    for counts in product(range(3),repeat=6):
        if not any(counts):
            continue
        sample = tuple((x,y) for x,y in product(range(3),range(2))
                       for _ in range(counts[2*x+y]))
        model,e,b = empirical(sample)
        check((e,b) == exhaustive(sample), "independent exact optima")
        test = tuple((x,1-y) for x,y in reversed(sample))
        check(score(model,test) == score_oracle(model,test), "independent held scorer")
        cases += 1
        nrows += len(sample)
    print(f"paper-only histograms={cases} rows={nrows} named=11 hard_errors=2 mean_square=5/24")


if __name__ == "__main__":
    main()
