"""Two study designs, exact synthetic variances. Pure Python, no hardware."""
from itertools import product
from statistics import mean, variance
from math import sqrt
import unittest

def complete(rows):
    values={}
    for r,s,d in rows:
        if (r,s) in values: raise ValueError("duplicate seed,scene")
        values[r,s]=d
    seeds=sorted({r for r,s in values}); scenes=sorted({s for r,s in values})
    if min(len(seeds),len(scenes))<2: raise ValueError("insufficient replication")
    if len(values)!=len(seeds)*len(scenes): raise ValueError("incomplete rectangle")
    return values,seeds,scenes

def estimate(rows):
    v,rs,ss=complete(rows); n,m=len(rs),len(ss)
    center=mean(v.values())
    row={r:mean(v[r,s] for s in ss) for r in rs}
    col={s:mean(v[r,s] for r in rs) for s in ss}
    msr=m*variance(row.values()); msc=n*variance(col.values())
    mse=sum((v[r,s]-row[r]-col[s]+center)**2 for r,s in v)/((n-1)*(m-1))
    # Moment estimate for a random crossed balanced design. May be negative.
    vr=(msr-mse)/m; vs=(msc-mse)/n
    return center, variance(row.values())/n, vr/n+vs/m+mse/(n*m), variance(v.values())/(n*m), (vr,vs,mse)

def demo():
    return [(r,s,2+rr+cc) for r,rr in enumerate((-2,0,2)) for s,cc in enumerate((-3,-1,1,3))]

class Tests(unittest.TestCase):
    def test_hand(self):
        a,b,c,d,e=estimate(demo())
        self.assertEqual(a,2); self.assertAlmostEqual(b,4/3); self.assertAlmostEqual(c,3)
        self.assertAlmostEqual(d,23/33); self.assertEqual(e,(4,20/3,0))
    def test_missing(self):
        with self.assertRaises(ValueError): estimate(demo()[:-1])
    def test_duplicate(self):
        with self.assertRaises(ValueError): estimate(demo()+demo()[:1])
    def test_symmetry(self):
        old=estimate(demo()); new=estimate([(s,r,x) for r,s,x in demo()])
        self.assertAlmostEqual(old[2],new[2]); self.assertNotEqual(old[1],new[1])

if __name__=="__main__":
    a,b,c,d,e=estimate(demo())
    print("mean",a,"fixed_scene_se",sqrt(b),"random_crossed_se",sqrt(c),"naive_se",sqrt(d))
    unittest.main()
