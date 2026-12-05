from fractions import Fraction as F
from itertools import product
from unittest import TestCase
from model import center,grid,load,inverse,linear,display


def axis(k):
    z=1j**k
    return int(z.real),int(z.imag)


def world(m,g):
    a,b=axis(m['turn'])
    x,y=m['origin']
    u,v=map(F,g)
    s=F(m['r'])
    return x+s*(a*u-b*v),y+s*(b*u+a*v)


def oracle(m,p):
    ex=world(dict(m,origin=(0,0)),(1,0))
    ey=world(dict(m,origin=(0,0)),(0,1))
    def contains(anchor):
        r=tuple(a-b for a,b in zip(p,anchor))
        return all(0<=sum(x*y for x,y in zip(r,e))<sum(z*z for z in e) for e in (ex,ey))
    found=[(i,j) for i,j in product(range(m['width']),range(m['height'])) if contains(world(m,(i,j)))]
    if len(found)>1:
        raise AssertionError('nonunique closed-open tile')
    return found[0] if found else None


class Audit(TestCase):
    def test_fixed(self):
        c=load()
        self.assertEqual([grid(c['map'],p) for p in c['points']],[(0,0),(1,1),None,None,(2,1)])
        self.assertEqual(center(c['rotated'],(2,1)),(F(-9,2),F(1,2)))
        self.assertEqual(linear(c['map'],(2,1)),5)
        self.assertEqual(display(c['map'],(2,1)),(2,0))
        self.assertEqual(center(dict(c['map'],r='1/2',origin=(0,0)),(1,0)),(F(3,4),F(1,4)))

    def test_geometry_in_world(self):
        c=load()['map']
        half=list(map(F,('-1/4','0','1/4','1/2','1','7/4','2','9/4','11/4','3','13/4')))
        for k,r,x,y in product(range(4),('1/2',1,2),half,half):
            m=dict(c,turn=k,r=r)
            p=world(m,(x,y))
            self.assertEqual(grid(m,p),oracle(m,p))

    def test_centers_addresses_and_guard(self):
        b=load()['map']
        for w,h,k in product((1,2,3),(1,2,4),range(4)):
            m=dict(b,width=w,height=h,turn=k)
            for addr,(j,i) in enumerate(product(range(h),range(w))):
                self.assertEqual(linear(m,(i,j)),addr)
                self.assertEqual(inverse(m,addr),(i,j))
                self.assertEqual(center(m,(i,j)),world(m,(F(i)+F(1,2),F(j)+F(1,2))))
                self.assertEqual(grid(m,center(m,(i,j))),(i,j))
            for ij in ((w,0),(-1,0),(0,h)):
                with self.assertRaises(ValueError):
                    linear(m,ij)
            with self.assertRaises(ValueError):
                inverse(m,-1)
            with self.assertRaises(ValueError):
                inverse(m,w*h)
        with self.assertRaises(ValueError):
            grid(dict(b,r=0),(0,0))
