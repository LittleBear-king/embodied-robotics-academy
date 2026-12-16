"""WM077 deterministic synthetic classroom cards; no external I/O."""
from fractions import Fraction as Q
from itertools import product, combinations
from collections import Counter

def require(ok):
    if not ok:
        raise RuntimeError("WM077 invariant failed")

def exact(groups, weights):
    # groups = (size, share_flag); ties share a single fair latent coin.
    maps = []
    for g, (m, tied) in enumerate(groups):
        maps.extend((g, 0 if tied else j) for j in range(m))
    keys = sorted(set(maps))
    lookup = {k: v for v, k in enumerate(keys)}
    values = [sum((w * draw[lookup[k]] for w, k in zip(weights, maps)), Q(0))
              for draw in product((0, 1), repeat=len(keys))]
    mean = sum(values, Q(0)) / len(values)
    return sum(((v-mean)**2 for v in values), Q(0)) / len(values)

def algebra(groups, weights):
    d = sum((w*w for w in weights), Q(0))
    cov = Q(0)
    base = 0
    for m, tied in groups:
        wr = weights[base:base+m]
        if tied:
            cov += 2 * sum((a*b for a,b in combinations(wr,2)), Q(0))
        base += m
    return (d+cov)/4

def folds(group_names, train, test):
    require(not (set(train) & set(test)))
    require(sorted(train+test) == list(range(len(group_names))))
    tr = {group_names[i] for i in train}
    te = {group_names[i] for i in test}
    return len(tr&te)

def main():
    cases=0
    for sizes in product(range(1,4), repeat=3):
        n=sum(sizes)
        for flags in product((False,True),repeat=3):
            groups=tuple(zip(sizes,flags))
            ws=[Q(1,n)]*n
            gs=[Q(1,3*m) for m in sizes for _ in range(m)]
            for weights in (ws,gs):
                require(exact(groups,weights) == algebra(groups,weights))
                cases+=1
    # Eight rows; either one seven-row group or four equally sized groups as specified.
    stuck=((7,True),(1,True))
    split=((2,True),)*4
    vars_=[exact(stuck,[Q(1,8)]*8),exact(split,[Q(1,8)]*8)]
    require(vars_ == [Q(25,128),Q(1,16)])
    names="AAAABBBB"
    leaky = folds(names,[0,1,4,5],[2,3,6,7])
    grouped = folds(names,[0,1,2,3],[4,5,6,7])
    require((leaky,grouped)==(2,0))
    # Identical marginal run lengths but sequences have different agreement at lag 1.
    runs=["00110011","01010101"]
    agreement=lambda s: sum(a==b for a,b in zip(s,s[1:]))
    require(Counter(runs[0])==Counter(runs[1]))
    require([agreement(s) for s in runs]==[4,0])
    print("formula/enumeration checks:",cases)
    print("same-row-budget variances:", *vars_)
    print("shared group keys (row/group splits):",leaky,grouped)
    print("equal marginal counts, lag-one agreement:",*(agreement(s) for s in runs))
if __name__ == "__main__":
    main()
