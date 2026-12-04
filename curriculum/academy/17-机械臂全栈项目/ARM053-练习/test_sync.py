import unittest
from fractions import Fraction as Q
from itertools import combinations,product
from sync_model import Axis,synchronize

def cap_area(T,a,v,end):
    lines=((a,Q(0)),(Q(0),v),(-a,a*T))
    cuts={Q(0),end}
    for (m,b),(n,c) in combinations(lines,2):
        if m!=n:
            x=(c-b)/(m-n)
            if 0<x<end:
                cuts.add(x)
    grid=sorted(cuts)
    total=Q(0)
    for lo,hi in zip(grid,grid[1:]):
        m,b=min(lines,key=lambda f: f[0]*(lo+hi)/2+f[1])
        total+=m*(hi*hi-lo*lo)/2+b*(hi-lo)
    return total,min(m*end+b for m,b in lines)

class Review(unittest.TestCase):
    def test_not_longest_distance_and_idle(self):
        r=synchronize((Axis("span",0,12,6,6),Axis("slow",3,-1,1,4),Axis("idle",9,9,1,1)))
        self.assertEqual((r.lower,r.duration,r.critical),(4,4,("slow",)))
        self.assertEqual(r.evaluate(0),(("span",0,0),("slow",3,0),("idle",9,0)))
        self.assertEqual(r.evaluate(4),(("span",12,0),("slow",-1,0),("idle",9,0)))
        q=synchronize((Axis("idle",3,3,1,1),),Q(3,2))
        self.assertEqual((q.lower,q.duration,q.critical),(0,0,()))
        self.assertEqual(q.evaluate(0),(("idle",3,0),))

    def test_independent_envelope_grid(self):
        # Independent fixture minima, not pulled from model fields.
        recipes=((0,2,3,0),(2,2,3,2),(-4,1,4,4),(12,6,6,3),(Q(1,4),1,2,1))
        count=0
        for triple,grid in product(product(recipes,repeat=3),(None,Q(3,2))):
            axes=tuple(Axis(str(i),i,i+d,Q(a),Q(v)) for i,(d,a,v,e) in enumerate(triple))
            r=synchronize(axes,grid)
            lower=max(e for d,a,v,e in triple)
            target=Q(lower)
            if grid is not None:
                # Search over exact grid points instead of using a ceiling formula.
                target=next(k*grid for k in range(8) if k*grid>=lower)
            self.assertEqual((r.lower,r.duration),(lower,target))
            for t in (Q(0),target/4,target/2,target):
                checked=r.evaluate(t)
                for axis,recipe,result in zip(axes,triple,checked):
                    d,a,v,e=recipe
                    if not e:
                        self.assertEqual(result,(axis.name,axis.q0,0))
                        continue
                    minimal=Q(e)
                    self.assertEqual(cap_area(minimal,Q(a),Q(v),minimal)[0],abs(d))
                    reduced=minimal-Q(1,20)
                    self.assertLess(cap_area(reduced,Q(a),Q(v),reduced)[0],abs(d))
                    ratio=minimal/target
                    s,w=cap_area(minimal,Q(a),Q(v),t*ratio)
                    sign=(1 if d>0 else -1)
                    self.assertEqual(result,(axis.name,axis.q0+sign*s,sign*ratio*w))
                    self.assertLessEqual(abs(result[2]),v)
            count+=1
        self.assertEqual(count,250)

    def test_tie_and_quantize(self):
        r=synchronize((Axis("a",0,2,2,4),Axis("b",0,-2,2,4)),Q(3,2))
        self.assertEqual((r.lower,r.duration,r.critical),(2,3,("a","b")))
        self.assertEqual(r.evaluate(3),(("a",2,0),("b",-2,0)))

    def test_domain_rejections(self):
        for args in (((),None),((Axis("a",0,1,2,4),),None),
                     ((Axis("a",0,2,2,4),),0),
                     ((Axis("a",0,2,2,4),Axis("a",0,2,2,4)),None),
                     ((Axis("a",True,2,2,4),),None)):
            with self.assertRaises(ValueError):
                synchronize(*args)
        with self.assertRaises(ValueError):
            synchronize((Axis("idle",0,0,2,4),)).evaluate(1)

if __name__ == "__main__":
    unittest.main()
