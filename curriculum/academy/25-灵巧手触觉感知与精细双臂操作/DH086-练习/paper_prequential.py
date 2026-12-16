"""DH086: exact, sequential forecasts of imaginary paper bits."""
from fractions import Fraction as F
from itertools import product
from math import prod


H = F(1,2)
Q = F(1,4)
U = F(3,4)


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def legal(rows, ys, priors):
    need(bool(priors) and all(v>0 for v in priors) and sum(priors)==1, "priors")
    need(len(rows)==len(ys), "alignment")
    need(all(len(r)==len(priors) and all(0<=q<=1 for q in r) for r in rows), "forecast")
    need(all(type(y) is int and y in (0,1) for y in ys), "label")


def streaming(rows, ys, priors):
    w = list(priors)
    out = []
    score = F(1)
    for row,y in zip(rows,ys):
        check = sum(w)
        if not check:
            break
        q = sum(wi*p for wi,p in zip(w,row))/check
        actual = q if y else 1-q
        score *= actual
        out.append((q,actual,score))
        w = [wi*(p if y else 1-p) for wi,p in zip(w,row)]
    return out


def recalculate(rows, ys, priors):
    # Recompute each expert's entire earlier prefix every round.
    out = []
    for t,row in enumerate(rows):
        previous = [
            priors[i]*prod(rows[j][i] if ys[j]==1 else 1-rows[j][i] for j in range(t))
            for i in range(len(priors))
        ]
        den = sum(previous)
        if not den:
            break
        for_one = sum(previous[i]*row[i] for i in range(len(priors)))
        for_zero = sum(previous[i]*(1-row[i]) for i in range(len(priors)))
        a = for_one if ys[t] else for_zero
        out.append((for_one/den,a/den,a))
    return out


def batch(rows,ys,priors):
    experts = tuple(prod((row[i] if y else 1-row[i] for row,y in zip(rows,ys)),start=F(1))
                    for i in range(len(priors)))
    payoff = sum(p*x for p,x in zip(priors,experts))
    switching = prod((max(row) if y else 1-min(row) for row,y in zip(rows,ys)),start=F(1))
    return payoff,experts,switching


def compare(rows,ys,priors):
    legal(rows,ys,priors)
    actual = streaming(rows,ys,priors)
    oracle = recalculate(rows,ys,priors)
    need(actual==oracle,"prefix signatures differ")
    z, scores, switching = batch(rows,ys,priors)
    whole = actual[-1][2] if actual else F(1)
    need(whole==z,"telescope")
    need(max(p*x for p,x in zip(priors,scores))<=z<=max(scores)<=switching,"comparators")
    return actual,(z,scores,switching)


def main():
    init = (H,H)
    rows = ((U,Q),)*3
    track, results = compare(rows,(1,1,0),init)
    need(tuple(q for q,_,_ in track)==(H,F(5,8),F(7,10)),"worked signatures")
    need(results==(F(3,32),(F(9,64),F(3,64)),F(27,64)),"three scores")
    flipped, _ = compare(rows,(1,1,1),init)
    need([q for q,_,_ in track]==[q for q,_,_ in flipped],"no current answer use")
    reverse, sums = compare(rows,(0,1,1),init)
    need(sums==results and track[1][0]!=reverse[1][0],"same final different history")
    left,_ = compare(rows,(0,0,0),init)
    right,_ = compare(rows,(0,1,1),init)
    need([q for q,_,_ in left[:2]]==[q for q,_,_ in right[:2]],"future edits preserve prefix")
    actual, (z,experts,_) = compare(rows[:2],(1,1),init)
    need(actual[-1][2]==F(5,16) and H*H < H*experts[0], "late feedback counterexample")
    cold_same = compare((rows[0],)*4,(1,1,1,1),init)[1][0]
    cold_opposite = compare((rows[0],)*4,(1,1,0,0),init)[1][0]
    need(cold_opposite==F(9,256) and cold_same==F(41,256) and z*z==F(25,256),
         "restart versus carried weights")
    identical = ((Q,Q),(U,U))
    id0,_ = compare(identical,(1,0),(Q,U))
    need(tuple(t[0] for t in id0)==(Q,U),"identity of two identical forecasters")
    stop,total = compare(((F(0),F(0)),(H,H)),(1,0),init)
    need(stop==[(F(0),F(0),F(0))] and not total[0],"zero evidence stop")
    need(compare((),(),init)[1]==(1,(1,1),1),"empty sheet")

    alphabet = (Q,H,U)
    one_round = tuple(product(alphabet, alphabet, (0,1)))
    cases = 0
    for n in range(4):
        for data in product(one_round,repeat=n):
            qs = tuple((a,b) for a,b,_ in data)
            ys = tuple(y for _,_,y in data)
            for pi in ((H,H),(Q,U),(U,Q)):
                compare(qs,ys,pi)
                cases += 1
    print(f"paper-only cases={cases} named=10")
    print("mixture=3/32 fixed=9/64 switching=27/64 late=1/4 reset=25/256")


if __name__ == "__main__":
    main()
