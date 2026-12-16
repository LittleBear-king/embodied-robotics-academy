from fractions import Fraction as F
from itertools import product
import numpy as np


def exact(records):
    table = [[F(1), F(x), F(y), F(z)] for x,y,z in records]
    if not table:
        return "many",None
    nr = len(table)
    row = 0
    for col in range(3):
        p = next((k for k in range(row,nr) if table[k][col]),None)
        if p is None:
            continue
        table[p],table[row] = table[row],table[p]
        d = table[row][col]
        table[row] = [v/d for v in table[row]]
        for k in range(nr):
            if k != row and table[k][col]:
                factor = table[k][col]
                table[k] = [v-factor*w for v,w in zip(table[k],table[row])]
        row += 1
    if any(not any(r[:3]) and r[3] for r in table):
        return "conflict",None
    if row < 3:
        return "many",None
    return "unique",tuple(r[3] for r in table[:3])


def numeric(records):
    if not records:
        return "many",None
    x,y,z = np.asarray(records,dtype=float).T
    a = np.column_stack((np.ones_like(x),x,y))
    rank = np.linalg.matrix_rank(a)
    if np.linalg.matrix_rank(np.column_stack((a,z))) > rank:
        return "conflict",None
    if rank < 3:
        return "many",None
    values = np.linalg.lstsq(a,z,rcond=None)[0]
    return "unique",values


def need(ok,msg):
    if not ok:
        raise RuntimeError(msg)


def verify(rows):
    s,v = exact(rows)
    t,w = numeric(rows)
    need(s==t, (rows,s,t))
    if s=="unique":
        need(np.allclose(np.array(v,dtype=float),w,rtol=0,atol=2e-12), rows)
        a,b,c = v
        need(all(a+b*x+c*y==z for x,y,z in rows), "full substitution")
    return s,v


def main():
    count = 0
    atoms = tuple(product(range(2),range(2),range(3)))
    for rows in product(atoms,repeat=3):
        verify(rows)
        count += 1
    base = ((0,0,1),(2,0,5),(0,2,7))
    checks = (
        (((0,0,1),(1,0,3),(2,0,5)), ("many",None)),
        (((0,0,1),(1,0,3),(2,0,6)), ("conflict",None)),
        (base,("unique",(1,2,3))),
        (base+((1,1,6),),("unique",(1,2,3))),
        (base+((1,1,7),),("conflict",None)),
        (base[::-1],("unique",(1,2,3))),
        (((0,0,1),(0,0,2)),("conflict",None)),
        ((),("many",None)),
    )
    for rows,want in checks:
        need(verify(rows)==want,(rows,want))
    eps = F(1,1000)
    almost = ((0,0,0),(1,0,0),(1,eps,eps))
    need(verify(almost)==("unique",(0,0,1)), "small independent direction")
    print(f"paper only: {count} finite dictionaries and 9 fixed controls")
    print("rational elimination and NumPy ranks agree")


if __name__ == "__main__":
    main()
