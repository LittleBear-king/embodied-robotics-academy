"""Exact Euclidean projection for bounded synthetic 2D polygons."""
from fractions import Fraction as F
from itertools import combinations
import unittest

TRI = (((-1,0),0),((0,-1),0),((1,1),2))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def pair(a,b,y,z):
    d=a[0]*b[1]-a[1]*b[0]
    if not d:
        return None
    return (F(y*b[1]-a[1]*z,d), F(a[0]*z-y*b[0],d))


def optimum(t, rows=TRI):
    # Scope: intersection contained in the base bounded triangle, zero normals excluded.
    if not all(item in rows for item in TRI) or any(a==(0,0) for a,b in rows):
        raise ValueError("outside bounded fixture scope")
    t=tuple(map(F,t))
    candidates={t}
    for a,b in rows:
        k=(dot(a,t)-b)/dot(a,a)
        candidates.add(tuple(x-k*s for x,s in zip(t,a)))
    for (a,b),(c,d) in combinations(rows,2):
        q=pair(a,c,b,d)
        if q is not None:
            candidates.add(q)
    feasible=[q for q in candidates if all(dot(a,q)<=b for a,b in rows)]
    if not feasible:
        return None
    return min(feasible,key=lambda q: dot(sub(q,t),sub(q,t)))


def simplex_oracle(t):
    x,y=map(F,t)
    p=max(F(0),x),max(F(0),y)
    if sum(p)<=2:
        return p
    u=min(F(2),max(F(0),(x-y+2)/2))
    return u,2-u


def active(q,rows):
    return tuple(i for i,(a,b) in enumerate(rows) if dot(a,q)==b)


def residuals(t,q,m,rows):
    g=tuple(dot(a,q)-b for a,b in rows)
    grad=sub(q,t)
    st=tuple(grad[k]+sum(v*a[k] for v,(a,_) in zip(m,rows)) for k in (0,1))
    return max((0,*g)),max((0,*(-x for x in m))),st,tuple(v*w for v,w in zip(m,g))


def dual_gap(t,q,m,rows):
    w=tuple(sum(v*a[k] for v,(a,_) in zip(m,rows)) for k in (0,1))
    dual=dot(w,t)-dot(w,w)/2-sum(v*b for v,(_,b) in zip(m,rows))
    return dot(sub(q,t),sub(q,t))/2-dual


def witnesses(t,q,rows):
    t=tuple(map(F,t))
    if q is None:
        return ()
    v=sub(t,q)
    idx=active(q,rows)
    result=set()
    for s in range(min(2,len(idx))+1):
        for seq in combinations(idx,s):
            m=[F(0)]*len(rows)
            if s==1:
                a=rows[seq[0]][0]
                m[seq[0]]=dot(a,v)/dot(a,a)
            elif s==2:
                a=rows[seq[0]][0]
                b=rows[seq[1]][0]
                p=pair((a[0],b[0]),(a[1],b[1]),v[0],v[1])
                if p is None:
                    continue
                m[seq[0]],m[seq[1]]=p
            r=residuals(t,q,m,rows)
            if r==(0,0,(0,0),(0,)*len(rows)):
                result.add(tuple(m))
    return tuple(sorted(result))


class Tests(unittest.TestCase):
    def test_primal_and_dual_all_states(self):
        expected=((F(1,2),F(1,2)),(F(1),F(1)),(F(2),F(0)))
        for t,point in zip(((F(1,2),F(1,2)),(2,2),(4,1)),expected):
            q=optimum(t)
            self.assertEqual(q,point)
            self.assertEqual(q,simplex_oracle(t))
            m=witnesses(t,q,TRI)
            self.assertTrue(m)
            self.assertTrue(all(dual_gap(tuple(map(F,t)),q,w,TRI)==0 for w in m))

    def test_oracle_dense_targets(self):
        for i in range(-8,13):
            for j in range(-8,13):
                t=F(i,3),F(j,3)
                self.assertEqual(optimum(t),simplex_oracle(t))
                self.assertTrue(witnesses(t,optimum(t),TRI))

    def test_tight_need_not_have_positive_multiplier(self):
        t=(3,1)
        q=optimum(t)
        self.assertEqual(q,(2,0))
        self.assertEqual(active(q,TRI),(1,2))
        self.assertEqual(witnesses(t,q,TRI),((0,0,1),))

    def test_redundant_active_rows_dual_not_unique(self):
        rows=TRI+(((2,2),4),)
        t=(2,2)
        q=optimum(t,rows)
        self.assertEqual(q,(1,1))
        m=witnesses(t,q,rows)
        self.assertEqual(m,((0,0,0,F(1,2)),(0,0,1,0)))
        self.assertTrue(all(dual_gap(t,q,w,rows)==0 for w in m))

    def test_empty_primal_infeasibility_certificate(self):
        rows=TRI+(((-1,0),-3),)
        self.assertIsNone(optimum((0,0),rows))
        mu=(0,1,1,1)
        self.assertEqual(tuple(sum(w*a[j] for w,(a,b) in zip(mu,rows)) for j in (0,1)),(0,0))
        self.assertEqual(sum(w*b for w,(a,b) in zip(mu,rows)),-1)

    def test_degenerate_segment_still_feasible(self):
        rows=TRI+(((-1,-1),-2),)
        t=(0,0)
        q=optimum(t,rows)
        self.assertEqual(q,(1,1))
        self.assertIn((0,0,0,1),witnesses(t,q,rows))
        self.assertEqual(dual_gap(t,q,(0,0,0,1),rows),0)

    def test_wrong_sign_and_stationarity_diagnostics(self):
        t=(2,2)
        q=optimum(t)
        self.assertEqual(residuals(t,q,(0,0,-1),TRI),(0,1,(-2,-2),(0,0,0)))


if __name__=="__main__":
    import sys
    if sys.argv[1:]==["--demo"]:
        for t in ((F(1,2),F(1,2)),(2,2),(4,1),(3,1)):
            q=optimum(t)
            print("target",t,"point",q,"active",active(q,TRI),"multipliers",witnesses(t,q,TRI))
        print("duplicate",witnesses((2,2),(1,1),TRI+(((2,2),4),)))
        print("empty",optimum((0,0),TRI+(((-1,0),-3),)))
    else:
        unittest.main()
