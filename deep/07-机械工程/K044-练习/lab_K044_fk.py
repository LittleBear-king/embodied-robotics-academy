"""Only analytic offline geometry with imaginary lengths and axes."""
from math import cos,sin,pi,dist
import unittest


def fk(q, side=1):
    a,b,c=q
    if side not in (-1,1):
        raise ValueError("side must be +/-1")
    y0=side*0.5
    x=2*sin(b)+sin(b+c)
    z=-2*cos(b)-cos(b+c)
    return x,y0-z*sin(a),z*cos(a)


def vector_rotate(v,axis,t):
    x,y,z=v
    if axis=="x":
        return x,cos(t)*y-sin(t)*z,sin(t)*y+cos(t)*z
    if axis=="y":
        return cos(t)*x+sin(t)*z,y,-sin(t)*x+cos(t)*z
    raise ValueError("bad axis")


def independent(q,side):
    a,b,c=q
    knee=vector_rotate((0,0,-2),"y",-b)
    foot=vector_rotate(vector_rotate((0,0,-1),"y",-c),"y",-b)
    x,y,z=vector_rotate(tuple(u+v for u,v in zip(knee,foot)),"x",a)
    return x,y+side/2,z


class Checks(unittest.TestCase):
    def match(self,p,r):
        for a,b in zip(p,r):
            self.assertAlmostEqual(a,b)

    def test_rest_and_bends(self):
        self.match(fk((0,0,0)),(0,.5,-3))
        self.match(fk((0,0,pi/2)),(1,.5,-2))
        self.match(fk((0,pi/2,0)),(3,.5,0))
        self.match(fk((pi/2,0,0)),(0,3.5,0))

    def test_independent(self):
        for q in ((.2,.3,-.4),(-.6,.3,.8),(0,0,0)):
            self.match(fk(q),independent(q,1))

    def test_mirror(self):
        for a,b,c in ((.4,.3,-.8),(0,.4,.1),(-.2,-.6,.5)):
            x,y,z=fk((a,b,c),1)
            self.match(fk((-a,b,c),-1),(x,-y,z))

    def test_wrong_roll_same_numeric_angles(self):
        a,b,c=.4,.3,-.8
        x,y,z=fk((a,b,c),1)
        self.assertGreater(dist(fk((a,b,c),-1),(x,-y,z)),.1)

    def test_reach_distance(self):
        for c in (0,pi,.7):
            actual=dist(fk((.7,-.2,c)),(0,.5,0))
            self.assertAlmostEqual(actual**2, 5+4*cos(c))

    def test_invalid_side(self):
        with self.assertRaises(ValueError):
            fk((0,0,0),0)


if __name__=="__main__":
    unittest.main(verbosity=2)
