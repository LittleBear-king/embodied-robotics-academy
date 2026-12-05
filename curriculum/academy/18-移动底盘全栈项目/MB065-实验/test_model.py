from fractions import Fraction as F
from itertools import product
from unittest import TestCase
from model import check,load,overlap


def segs(a):
    return zip(a,a[1:]+a[:1])


def cross(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def bounded(a,b,c):
    return all(min(x,y)<=z<=max(x,y) for x,y,z in zip(a,b,c))


def intersect(a,b,c,d):
    x,y,z,w=cross(a,b,c),cross(a,b,d),cross(c,d,a),cross(c,d,b)
    return (x*y<0 and z*w<0 or
            any(val==0 and bounded(u,v,p) for val,u,v,p in
                ((x,a,b,c),(y,a,b,d),(z,c,d,a),(w,c,d,b))))


def inside(poly,p):
    signs={0 if v==0 else 1 if v>0 else -1 for v in (cross(a,b,p) for a,b in segs(poly))}
    return not {1,-1}<=signs


def independent(a,b):
    return inside(a,b[0]) or inside(b,a[0]) or any(intersect(x,y,u,v) for x,y in segs(a) for u,v in segs(b))


def shifted(body,x,y,k=0):
    return tuple((x+b,y-a) if k else (x+a,y+b) for a,b in body)


class Audit(TestCase):
    def test_frozen(self):
        c=load()
        r={key:check(c['size'],c['obstacle'],poly) for key,poly in c['cases'].items()}
        self.assertEqual((r['touching_strip']['exact'],r['touching_strip']['center_proxy'],r['touching_strip']['cover_proxy']),(True,False,True))
        self.assertEqual((r['same_cell_clear']['exact'],r['same_cell_clear']['cover_proxy']),(False,True))
        self.assertTrue(r['edge_contact']['exact'])
        triangle=((0,0),(2,0),(0,2))
        self.assertFalse(overlap(triangle,((1,F(3,2)),(2,F(3,2)),(2,2),(1,2))))
        self.assertTrue(overlap(triangle,((1,1),(2,1),(2,2),(1,2))))

    def test_world_oracle_and_outer_proxy(self):
        a=((F(1,5),F(1,5)),(F(3,10),F(1,5)),(F(3,10),F(4,5)),(F(1,5),F(4,5)))
        triangle=((0,0),(2,0),(0,2))
        bodies=(((0,0),(F(1,2),0),(F(1,2),F(1,4)),(0,F(1,4))),
                ((0,0),(F(1,2),0),(0,F(1,3))))
        qs=tuple(F(i,4) for i in range(13))
        for obs,shape,x,y,k in product((a,triangle),bodies,qs,qs,(0,1)):
            b=shifted(shape,x,y,k)
            ref=independent(obs,b)
            self.assertEqual(overlap(obs,b),ref)
            rep=check((3,3),obs,b)
            if rep['state']=='evaluated':
                self.assertEqual(rep['exact'],ref)
                if ref:
                    self.assertTrue(rep['cover_proxy'])
