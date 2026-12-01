"""Paper mass properties and ideal proxy geometry, standard library only."""
from dataclasses import dataclass
from math import isfinite, prod
import unittest


@dataclass(frozen=True)
class Box:
    center: tuple[float, float, float]
    size: tuple[float, float, float]
    mass: float = 0.


REFERENCE = (
    Box((0,0,0), (.16,.10,.06), .8),
    Box((.10,0,.02), (.04,.06,.02), .1),
    Box((-.07,0,0), (.02,.08,.04), .2),
)
CONTACTS = (
    Box((0,.04,0), (.06,.02,.04)),
    Box((0,-.04,0), (.06,.02,.04)),
)
ENVELOPE = Box((0,0,0),(.06,.10,.04))
NARROW = (Box((0,.04,0),(.06,.01,.04)),Box((0,-.04,0),(.06,.01,.04)))


def aggregate(boxes):
    if not boxes or any(not (isfinite(b.mass) and b.mass > 0
                        and all(isfinite(x) and x > 0 for x in b.size)
                        and all(isfinite(x) for x in b.center)) for b in boxes):
        raise ValueError("paper mass configuration must be finite and positive")
    mass = sum(b.mass for b in boxes)
    com = tuple(sum(b.mass*b.center[i] for b in boxes)/mass for i in range(3))
    tensor = [[0.]*3 for _ in range(3)]
    for b in boxes:
        d = [b.center[i]-com[i] for i in range(3)]
        for i in range(3):
            for j in range(3):
                if i==j:
                    tensor[i][i] += b.mass*sum(b.size[k]**2/12+d[k]**2
                                                for k in range(3) if k != i)
                else:
                    tensor[i][j] -= b.mass*d[i]*d[j]
    return mass, com, tensor


def sphere_overlaps(b, point, radius):
    if (not isfinite(radius) or radius < 0 or not all(isfinite(v) for v in point)
        or not all(isfinite(v) for v in b.center)
        or not all(isfinite(v) and v > 0 for v in b.size)):
        raise ValueError("invalid proxy probe")
    dist2 = sum(max(abs(p-c)-a/2,0)**2 for p,c,a in zip(point,b.center,b.size))
    return dist2 <= radius**2


def occupied(boxes,point,r=.001):
    return any(sphere_overlaps(b,point,r) for b in boxes)


class Checks(unittest.TestCase):
    def test_reference_mass_and_center(self):
        mass,c,j=aggregate(REFERENCE)
        self.assertAlmostEqual(mass,1.1)
        self.assertAlmostEqual(c[0],-.004/1.1)
        self.assertEqual(c[1],0.)
        self.assertAlmostEqual(c[2],.002/1.1)
        self.assertAlmostEqual(j[0][2],-(.0002 - 1.1*c[0]*c[2]))
        self.assertAlmostEqual(j[0][2],j[2][0])

    def test_same_mass_center_is_not_same_tensor(self):
        m,c,J=aggregate(REFERENCE)
        n,d,K=aggregate((Box(c,(.16,.10,.06),m),))
        self.assertEqual((m,c),(n,d))
        self.assertNotAlmostEqual(K[1][1],J[1][1])
        self.assertEqual(K[0][2],0.)

    def test_origin_translation_invariant(self):
        v=(.2,-.3,.42)
        more=tuple(Box(tuple(a+b for a,b in zip(p.center,v)),p.size,p.mass)
                   for p in REFERENCE)
        m,c,j=aggregate(REFERENCE)
        n,d,k=aggregate(more)
        self.assertEqual(m,n)
        for i in range(3):
            self.assertAlmostEqual(d[i]-c[i],v[i])
            for l in range(3):
                self.assertAlmostEqual(j[i][l],k[i][l])

    def test_shape_gap_and_edge(self):
        for reference, outer, narrow, point in ((False,True,False,(0,0,0)),
             (True,True,False,(0,.048,0)), (True,True,True,(0,.04,0)),
             (False,False,False,(.05,0,0))):
            self.assertEqual(occupied(CONTACTS,point),reference)
            self.assertEqual(occupied((ENVELOPE,),point),outer)
            self.assertEqual(occupied(NARROW,point),narrow)

    def test_invalid_data_not_no_collision(self):
        with self.assertRaises(ValueError):
            aggregate((Box((0,0,0),(.01,-.1,.2),1),))
        with self.assertRaises(ValueError):
            sphere_overlaps(ENVELOPE,(float("nan"),0,0),.002)


if __name__ == "__main__":
    m,c,J=aggregate(REFERENCE)
    print("paper reference",m,c,J)
    print("equal mass and center proxy",aggregate((Box(c,(.16,.10,.06),m),)))
    print("collision union and outer proxy m^3", sum(prod(x.size) for x in CONTACTS),
          prod(ENVELOPE.size))
    unittest.main(verbosity=2)
