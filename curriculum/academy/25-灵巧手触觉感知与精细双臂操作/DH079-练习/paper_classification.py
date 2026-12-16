"""DH079: pure-paper nominal review and hierarchy audit."""
from fractions import Fraction as F
from itertools import product
import numpy as np


G = (0,0,1,1)


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def align(left, right):
    def idx(rows):
        out = {}
        for k, v in rows:
            need(k not in out, "duplicate paper id")
            need(type(v) is int and 0 <= v < 4, "unknown label")
            out[k] = v
        return out
    a, b = idx(left), idx(right)
    need(bool(a) and a.keys() == b.keys(), "unpaired paper ids")
    return tuple((a[k],b[k]) for k in sorted(a))


def score(obs, exp):
    return None if exp == 1 else (obs-exp)/(1-exp)


def weighted(obs, exp):
    return None if exp == 0 else 1-obs/exp


def by_grid(pairs):
    n = len(pairs)
    c = [[0]*4 for _ in range(4)]
    e = [[0]*2 for _ in range(2)]
    for a,b in pairs:
        c[a][b] += 1
    for a,b in product(range(4), repeat=2):
        e[G[a]][G[b]] += c[a][b]
    def base(mat):
        r = [sum(row) for row in mat]
        s = [sum(col) for col in zip(*mat)]
        po = F(sum(mat[i][i] for i in range(len(mat))), n)
        pe = F(sum(a*b for a,b in zip(r,s)), n*n)
        return po,pe,score(po,pe)
    lower, upper = base(c),base(e)
    # Same-root unequal costs one, and cross-root costs two.
    a, b = upper[0]-lower[0], upper[1]-lower[1]
    lo, le = a+2*(1-upper[0]), b+2*(1-upper[1])
    return (tuple(map(tuple,c)),tuple(map(tuple,e)),lower,upper,(lo, le, weighted(lo,le)))


def by_rows(pairs):
    rows = np.asarray(pairs, dtype=np.int64)
    roots = np.take(np.array(G), rows)
    n = len(pairs)
    def compute(data, k):
        x, y = data.T
        a = np.eye(k, dtype=np.int64)[x]
        b = np.eye(k, dtype=np.int64)[y]
        matrix = a.T @ b
        po = F(int((x == y).sum()),n)
        pe = F(int((x[:,None] == y[None,:]).sum()),n*n)
        return tuple(map(tuple,matrix.tolist())), (po,pe,score(po,pe))
    c, leaf = compute(rows,4)
    e, root = compute(roots,2)
    x,y = rows.T
    z,w = roots.T
    lo = F(int((x!=y).sum() + (z!=w).sum()),n)
    le = F(int((x[:,None]!=y[None,:]).sum() + (z[:,None]!=w[None,:]).sum()),n*n)
    return c,e,leaf,root,(lo,le,weighted(lo,le))


def compare(pairs):
    a = by_grid(pairs)
    need(a == by_rows(pairs), "independent paths")
    c,e,leaf,root,work = a
    need(root[0] >= leaf[0] and root[1] >= leaf[1], "coarsening rates")
    if leaf[2] is not None and root[2] is not None:
        A, B = root[0]-leaf[0], root[1]-leaf[1]
        derived = (A*(1-leaf[1])-B*(1-leaf[0]))/((1-root[1])*(1-leaf[1]))
        need(root[2]-leaf[2] == derived, "coarsening identity")
    t = by_grid(tuple((y,x) for x,y in pairs))
    need(t == (tuple(zip(*c)),tuple(zip(*e)),leaf,root,work), "transpose")
    return a


def matrix_pairs(off_diagonals):
    return tuple((i,i) for i in range(4) for _ in range(2))+tuple(off_diagonals)


def reject(left,right,want):
    try:
        align(left,right)
    except ValueError as e:
        need(str(e)==want,"different diagnosis")
    else:
        raise ValueError("wrongly aligned")


def main():
    cross = [(0,2),(2,0),(1,3),(3,1)]*2
    sibling = [(0,1),(1,0),(2,3),(3,2)]*2
    ra, rb = compare(matrix_pairs(cross)), compare(matrix_pairs(sibling))
    need(ra[2] == rb[2] == (F(1,2),F(1,4),F(1,3)), "two equal fine summaries")
    need(ra[3] == (F(1,2),F(1,2),F(0)) and rb[3] == (1,F(1,2),1), "two outcomes")
    alter = [(0,1),(2,0),(1,3),(3,2)]+cross[4:]
    rc = compare(matrix_pairs(alter))
    need(rc[3] == (F(5,8),F(1,2),F(1,4)), "observed gain with coefficient loss")
    rare = compare(((0,0),)*8+((0,1),(1,0)))
    need(rare[2] == (F(4,5),F(41,50),F(-1,9)), "rare label")
    need(compare(((2,2),)*2)[2:] == ((1,1,None),(1,1,None),(0,0,None)), "undefined")
    left=(("p",0),("q",1))
    need(align(left,(("q",1),("p",0))) == ((0,0),(1,1)), "identity alignment")
    reject(left,(("p",0),("p",1)),"duplicate paper id")
    reject(left,(("p",0),("r",1)),"unpaired paper ids")
    reject(left,(("p",0),("q",True)),"unknown label")
    options = tuple(product(range(4),repeat=2))
    cases = 0
    for n in range(1,4):
        for pairs in product(options,repeat=n):
            compare(pairs)
            cases += 1
    print(f"paper-only cases={cases} named=9 leaf_coeff=1/3 roots=0,1,1/4")


if __name__ == "__main__":
    main()
