from dataclasses import replace
from itertools import product
from unittest import TestCase
from paper_replay import Manifest, Row, classroom_sil, geometry, geometry_reader, project

SCRIPT=(
 Row('s0','sample',0,0,0,(0,0)),
 Row('intend','intent',1,0,1,(2,0)),
 Row('c2','cut',2,0),
 Row('c3a','cut',3,0),
 Row('s1','sample',3,1,1,(1,1)),
 Row('c4','cut',4,0),
 Row('c5','cut',5,0),
)

def rotate(v, count):
    x,y=v
    for _ in range(count):
        x,y=-y,x
    return x,y

def reference(x,age):
    raw=tuple(x)
    traced=[]
    for cut in sorted((r for r in raw if r.kind=='cut'),key=lambda c:(c.visible,c.order)):
        feasible = {r for r in raw if r.kind=='sample'
                    and (r.visible,r.order)<(cut.visible,cut.order)
                    and r.sampled in range(max(0,cut.visible-age),cut.visible+1)}
        if not feasible:
            traced.append((cut.name,None,None))
            continue
        best=max(feasible,key=lambda r:(r.sampled,r.visible,r.order))
        a,b=best.angles
        dx,dy=rotate((1,0),b)
        spot=rotate((2+dx,dy),a)
        traced.append((cut.name,best.name,spot))
    return tuple(traced)

class ReplayTest(TestCase):
    def test_fixed_log_and_exclude_future(self):
        fixed=(('c2','s0',(3,0)),('c3a','s0',(3,0)),('c4','s1',(-1,2)),('c5',None,None))
        self.assertEqual(geometry_reader(SCRIPT),fixed)
        self.assertEqual(geometry_reader(reversed(SCRIPT)),fixed)
        self.assertEqual(classroom_sil(SCRIPT),(('c2','s0','paper_nonnegative'),
                            ('c3a','s0','paper_nonnegative'),('c4','s1','paper_negative'),('c5',None,'unobserved')))
        later=tuple(replace(r,angles=(3,3)) if r.name=='s1' else r for r in SCRIPT)
        self.assertEqual(geometry_reader(later)[:2],fixed[:2])
        self.assertNotEqual(geometry_reader(later)[2],fixed[2])
        tie=tuple(replace(r,order=2) if r.name=='c3a' else r for r in SCRIPT)
        self.assertEqual(geometry_reader(tie)[1],('c3a','s1',(-1,2)))

    def test_validation_and_independent_rotation(self):
        for a,b in product(range(4),repeat=2):
            dx,dy=rotate((1,0),b)
            self.assertEqual(geometry((a,b)),rotate((2+dx,dy),a))
        for bad in (replace(SCRIPT[0],era='wrong'),replace(SCRIPT[0],name='s0',order=12),
                    Row('bad','cut',0,0),Row('bad','sample',0,1,1,(0,0)),
                    Row('bad','sample',1,1,1,(True,0)),Row('bad','cut',7,0,7,(0,0))):
            with self.assertRaises(ValueError): tuple(project(SCRIPT+(bad,)))
        with self.assertRaises(ValueError): geometry_reader(SCRIPT,Manifest(model='actual'))
        self.assertEqual(geometry_reader((Row('x','cut',0,0),)),(('x',None,None),))

    def test_factorial_log_shapes(self):
        n=0
        for (a,b),(c,d),ts,cs,age in product(product(range(4),repeat=2), product(range(4),repeat=2),
                            ((0,1),(1,3),(2,2),(0,2)),((1,0),(2,0),(2,4),(3,1)),(0,1,3)):
            # Sample ordering keys are 2 and 3, never shared with the cut.
            sa,ra=ts
            ct,ci=cs
            rows=(Row('s','sample',1,2,1,(a,b)),Row('t','sample',ra,3,sa,(c,d)),
                  Row('k','cut',ct,ci),Row('intent','intent',0,0,0,(1,1)))
            want=reference(rows,age)
            manifest=Manifest(age=age)
            self.assertEqual(geometry_reader(rows,manifest),want)
            self.assertEqual(classroom_sil(rows,manifest),
                             tuple((cut,src,'unobserved' if p is None else 'paper_nonnegative' if p[0]>=0
                                    else 'paper_negative') for cut,src,p in want))
            n+=1
        self.assertEqual(n,12288)
