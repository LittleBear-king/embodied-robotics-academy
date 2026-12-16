from collections import defaultdict
from fractions import Fraction as F
from itertools import product

ACTIONS = ("KEEP", "SWAP", "STAMP")
STATES = tuple(product(range(5), (0, 1)))
PRIOR = (((2, 0), F(2, 3)), ((2, 1), F(1, 3)))

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def advance(state, label):
    need(state in STATES, "bad_state")
    need(label in ACTIONS, "bad_label")
    q, bit = state
    if label == "KEEP":
        return q, bit
    if label == "SWAP":
        return q, 1-bit
    return (q+bit) % 5, bit

def explicit(state, label):
    q, b = state
    stamp_on = (1, 2, 3, 4, 0)
    grids = {
        "KEEP": ((0,1,2,3,4), (0,1,2,3,4)),
        "SWAP": ((0,1,2,3,4), (0,1,2,3,4)),
        "STAMP": ((0,1,2,3,4), stamp_on),
    }
    return grids[label][b][q], (1-b if label == "SWAP" else b)

def visible(state):
    return state[0]

def forecast(belief, label):
    need(sum(p for _,p in belief) == 1 and all(p > 0 for _,p in belief), "bad_mass")
    result = defaultdict(F)
    for s,p in belief:
        result[advance(s,label)] += p
    return tuple(sorted(result.items()))

def marginal(belief):
    result = defaultdict(F)
    for s,p in belief:
        result[visible(s)] += p
    return tuple(sorted(result.items()))

def update(belief, label, seen):
    kept = [(s,p) for s,p in forecast(belief,label) if visible(s) == seen]
    normalizer = sum(p for _,p in kept)
    need(normalizer > 0, "impossible_observation")
    return tuple((s,p/normalizer) for s,p in kept)

def trace(state, labels):
    seen = []
    for label in labels:
        state = advance(state,label)
        seen.append(visible(state))
    return tuple(seen)

def reject(fn, expected):
    try:
        fn()
    except ValueError as exc:
        need(str(exc) == expected, "wrong_rejection")
    else:
        raise ValueError("bad_accept")

def main():
    for st,label in product(STATES,ACTIONS):
        need(advance(st,label) == explicit(st,label), "table")
    l = marginal(forecast(PRIOR,"STAMP"))
    r = marginal(forecast(forecast(PRIOR,"SWAP"),"STAMP"))
    need(l == ((2,F(2,3)),(3,F(1,3))) and r == ((2,F(1,3)),(3,F(2,3))), "marginal")
    need(trace((2,0),("SWAP","STAMP")) == (2,3) and
         trace((2,0),("STAMP","SWAP")) == (2,2), "order")
    left = update(PRIOR,"STAMP",2)
    right = update(left,"SWAP",2)
    need(left == (((2,0), F(1)),) and right == (((2,1), F(1)),), "posterior")
    need(marginal(forecast(left,"STAMP")) == ((2,F(1)),) and
         marginal(forecast(right,"STAMP")) == ((3,F(1)),), "history_alias")
    need(update(PRIOR,"KEEP",2) == PRIOR, "uninformative")
    reject(lambda: advance((2,2),"KEEP"), "bad_state")
    reject(lambda: advance((2,0),"UNKNOWN"), "bad_label")
    reject(lambda: forecast((((2,0),F(1,2)),),"KEEP"), "bad_mass")
    reject(lambda: update(PRIOR,"KEEP",3), "impossible_observation")
    print("10 symbolic states x 3 labels verified on two paths")
    print("STAMP visible: 2=2/3,3=1/3; SWAP then STAMP: 2=1/3,3=2/3")
    print("same observed 2 after different histories; next STAMP point masses 2 vs 3")
    print("four invalid inputs rejected; fictional paper labels only")

if __name__ == "__main__":
    main()
