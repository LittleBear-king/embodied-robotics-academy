"""Synthetic point sets and axial vectors, not manufacturing or device data."""
import unittest


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def cross(a,b):
    x,y,z=a; u,v,w=b
    return y*w-z*v,z*u-x*w,x*v-y*u


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def mirror(v):
    return v[0],-v[1],v[2]


def proper(v):
    return -v[0],-v[1],v[2]


def axial(v):
    return tuple(-x for x in mirror(v))


def handed(points):
    p,a,b,c=points
    return dot(cross(sub(a,p),sub(b,p)),sub(c,p))


BRACKET=((0,0,0),(2,0,0),(0,1,0),(0,0,3))
SHARED={(x,y,z) for x in (-2,2) for y in (0,1) for z in (0,2)}


class Tests(unittest.TestCase):
    def test_same_looking_map_different_parity(self):
        self.assertEqual(handed(BRACKET),6)
        self.assertEqual(handed(tuple(map(mirror,BRACKET))),-6)
        self.assertEqual(handed(tuple(map(proper,BRACKET))),6)
        self.assertNotEqual(tuple(map(proper,BRACKET)),tuple(map(mirror,BRACKET)))

    def test_frame_repair(self):
        x,y,z=(1,0,0),(0,1,0),(0,0,1)
        axes=tuple(map(mirror,(x,y,z)))
        self.assertNotEqual(cross(*axes[:2]),axes[2])
        new=(axes[0],tuple(-i for i in axes[1]),axes[2])
        self.assertEqual(cross(*new[:2]),new[2])

    def test_axial_velocity_correspondence(self):
        w,r=(1,2,3),(2,0,-4)
        self.assertEqual(mirror(cross(w,r)),cross(axial(w),mirror(r)))
        self.assertNotEqual(mirror(cross(w,r)),cross(mirror(w),mirror(r)))

    def test_shareable_unlabeled_geometry(self):
        self.assertEqual({proper(v) for v in SHARED},{mirror(v) for v in SHARED})
        labeled_front=(2,1,2)
        self.assertNotEqual(proper(labeled_front),mirror(labeled_front))

    def test_signed_axes_for_common_frame(self):
        self.assertEqual(axial((1,0,0)),(-1,0,0))
        self.assertEqual(axial((0,1,0)),(0,1,0))
        self.assertEqual(axial((0,0,1)),(0,0,-1))


if __name__=="__main__":
    unittest.main(verbosity=2)
