"""Exact synthetic noise examples; no sensor, network, or data input."""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
from itertools import product
import json

SIGNS = (-1, 1)
H = F(1, 2)


def require(ok, why):
    if not ok:
        raise ValueError(why)


def moments(items):
    mean = sum(items) / len(items)
    return mean, sum((x-mean)**2 for x in items) / len(items)


def integrate(items):
    p = v = F(0)
    for a in items:
        p += H*v + H*H*a/2
        v += H*a
    return v, p


def theoretical_covariance(loading, weight):
    cov = [[sum(x*y for x,y in zip(a,b)) for b in loading] for a in loading]
    return sum(weight[i]*cov[i][j]*weight[j] for i,j in product(range(4),repeat=2))


def allan(items, m):
    n = len(items)//m
    if n < 2:
        return None
    avg = [F(sum(items[i*m:(i+1)*m]),m) for i in range(n)]
    return sum((a-b)**2 for a,b in zip(avg,avg[1:])) / (2*(n-1))


def report():
    a = list(product(SIGNS,repeat=4))
    b = [(s,)*4 for s in SIGNS]
    c = [(s,-s,s,-s) for s in SIGNS]
    mixed = [tuple(F(x)+F(s,2) for x in row) for row in a for s in SIGNS]
    identity = [[int(i==j) for j in range(4)] for i in range(4)]
    loadings = [identity, [[1]]*4, [[1],[-1],[1],[-1]],
                [row+[F(1,2)] for row in identity]]
    rate_coeff = [H]*4
    pos_coeff = list(map(lambda i:F(i,8), (7,5,3,1)))
    cases = {}
    for name, rows, loading in zip(("A","B","C","mixed"),(a,b,c,mixed),loadings):
        final = [integrate(row) for row in rows]
        ang, pos = ([pt[i] for pt in final] for i in (0,1))
        avar = moments(ang)[1]
        pvar = moments(pos)[1]
        require(avar == theoretical_covariance(loading,rate_coeff), name+" angle covariance")
        require(pvar == theoretical_covariance(loading,pos_coeff), name+" position covariance")
        cases[name] = {"paths":len(rows), "angle_variance":avar, "position_variance":pvar,
                       "strict":F(sum(abs(w)>1 for w in ang),len(ang)),
                       "inclusive":F(sum(abs(w)>=1 for w in ang),len(ang))}
    hist = dict(Counter(integrate(row)[0] for row in a))
    require(hist == dict(zip(range(-2,3),(1,4,6,4,1))),"A histogram")
    require([cases[k]["angle_variance"] for k in cases] == [1,4,0,2],"four variances")
    require([cases[k]["position_variance"] for k in ("A","B","C")] ==
            [F(21,16),4,F(1,4)],"position weights")
    require(cases["A"]["strict"] == F(1,8) and cases["A"]["inclusive"] == F(5,8),"limits")
    walks = {"left":[], "right":[]}
    for row in a:
        bias = l = r = F(0)
        for sign in row:
            l += H*bias
            bias += F(sign,2)
            r += H*bias
        walks["left"].append(l)
        walks["right"].append(r)
    walk_vars = {k:moments(v)[1] for k,v in walks.items()}
    require(walk_vars == {"left":F(7,8),"right":F(15,8)},"walk exact")
    require(walk_vars["left"] == sum(k*k for k in range(4))/F(16) and
            walk_vars["right"] == sum(k*k for k in range(1,5))/F(16),"walk squared weights")
    patterns = {"P":(1,-1)*4,"Q":(1,)*4+(-1,)*4,"R":(1,)*8}
    ad = {name:[allan(seq,m) for m in (1,2,4,8)] for name,seq in patterns.items()}
    require(ad == {"P":[2,0,0,None],"Q":[F(2,7),F(2,3),2,None],
                   "R":[0,0,0,None]},"Allan")
    unequal = sum(x*h for x,h in zip(c[1],[F(3,4), F(1,4)]*2))
    require(unequal == 1 and integrate(c[1])[0] == 0,"time weights")
    require(integrate([1,0,0,0]) == (H,F(7,8)) and
            integrate([0,0,0,1]) == (H,F(1,8)),"impulse reference")
    return {"ensembles":cases, "hist_A":{str(k):v for k,v in sorted(hist.items())},
            "bias_walk":walk_vars, "allan_nonoverlap":ad,
            "wrong_independent_mixed":F(5,4), "unequal_time_C":unequal}


def main():
    p = ArgumentParser()
    p.add_argument("--report",required=True,action="store_true")
    p.parse_args()
    print(json.dumps(report(),default=str,sort_keys=True,separators=(",",":")))


if __name__ == "__main__":
    main()
