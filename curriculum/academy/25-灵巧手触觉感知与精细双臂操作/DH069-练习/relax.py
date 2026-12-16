"""Deterministic offline two-variable bounded rational polytope teaching case."""
from fractions import Fraction as F
from itertools import combinations
from scipy.optimize import linprog

BASE = ((-1,0,0),(1,0,4),(0,-1,0),(0,1,4),(-1,-1,-2),(1,1,4))
# Each row is a*x + b*y <= c. An ideal equality adds both signs.
DIAGONAL = ((1,-1,0),(-1,1,0))
VERTICAL = ((1,0,3),(-1,0,-3))
IMPOSSIBLE = ((1,0,5),(-1,0,-5))
LIMIT = F(2)

def extrema_exact(rows):
    candidates = []
    for (a,b,c),(d,e,f) in combinations(rows, 2):
        determinant = a*e-b*d
        if determinant == 0:
            continue
        x,y = F(c*e-b*f,determinant),F(a*f-c*d,determinant)
        if all(i*x+j*y<=k for i,j,k in rows):
            candidates.append((x,y))
    return (min(x for x,_ in candidates),max(x for x,_ in candidates)) if candidates else None

def extrema_highs(rows):
    a = [(p,q) for p,q,_ in rows]
    b = [r for _,_,r in rows]
    lo = linprog((1,0),A_ub=a,b_ub=b,bounds=[(None,None)]*2,method="highs")
    hi = linprog((-1,0),A_ub=a,b_ub=b,bounds=[(None,None)]*2,method="highs")
    if lo.status == hi.status == 2:
        return None
    if not (lo.success and hi.success):
        raise RuntimeError(f"solver status {(lo.status,hi.status)}")
    return lo.fun,-hi.fun

def classify(extrema):
    if extrema is None:
        return "inconsistent"
    lo,hi=extrema
    if hi <= LIMIT:
        return "all-within"
    if lo > LIMIT:
        return "all-outside"
    return "mixed"

def require(ok, label):
    if not ok:
        raise RuntimeError(label)

def main():
    fixtures = (
        ("observed",BASE,(F(0),F(4)),"mixed"),
        ("diagonal",BASE+DIAGONAL,(F(1),F(2)),"all-within"),
        ("vertical",BASE+VERTICAL,(F(3),F(3)),"all-outside"),
        ("impossible",BASE+IMPOSSIBLE,None,"inconsistent"),
        ("both-hypotheses",BASE+DIAGONAL+VERTICAL,None,"inconsistent"),
        ("duplicate-row",BASE+BASE[:1],(F(0),F(4)),"mixed"),
    )
    for label, rows, expected, verdict in fixtures:
        exact = extrema_exact(rows)
        numeric = extrema_highs(rows)
        require(exact == expected and classify(exact) == verdict,label+" exact/class")
        require((numeric is None) == (exact is None),label+" status")
        if exact is not None:
            require(all(abs(float(p)-q)<1e-9 for p,q in zip(exact,numeric)),label+" numeric")
        require(extrema_exact(rows[::-1]) == exact,label+" row order")
        print(f"{label}: {exact}; {verdict}")
    print(f"{len(fixtures)} synthetic fixtures checked; no physical data")

if __name__=="__main__":
    main()
