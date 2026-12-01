"""Exact synthetic 1D backward exit witnesses and coarse abstractions."""
from fractions import Fraction as F
import math
import sys
import unittest

U=(F(-1,4), F(0), F(1,4))
D=F(1,2)
H=F(1,2)
NODES=tuple(i*H for i in range(-16,17))


def snapped(x,h=H):
    return h*math.floor(x/h+F(1,2))


def nearest_layers(n,nodes=NODES):
    tube={x for x in nodes if x<=0}
    out=[tube]
    for _ in range(n):
        tube=tube|{x for x in nodes if all(
            any(snapped(x+u+w) in tube for w in (-D,D)) for u in U)}
        out.append(tube)
    return out


def intersect(a,b):
    return max(a[0],b[0])<=min(a[1],b[1])


def cell(x):
    return x-H/2,x+H/2


def outer_layers(n,nodes=NODES):
    marked={x for x in nodes if cell(x)[0]<=0}
    support=(cell(nodes[0])[0],cell(nodes[-1])[1])
    result=[marked]
    for _ in range(n):
        worst=[cell(x) for x in sorted(marked)]
        def possible_bad(x,u):
            lo,hi=cell(x)
            image=(lo+u-D,hi+u+D)
            # Leave computation support -> uncertified, fail closed.
            return (image[0]<support[0] or image[1]>support[1] or
                    any(intersect(image,g) for g in worst))
        marked=marked|{x for x in nodes if all(possible_bad(x,u) for u in U)}
        result.append(marked)
    return result


def continuous_exact(x,n):
    return x<=n*(D-max(U))


class Evidence(unittest.TestCase):
    def test_exact_threshold_is_attained_by_independent_sequences(self):
        for n in range(1,6):
            h=n/4
            boundary=F(n,4)
            x=boundary
            # All control words lose to constant worst disturbance.
            for u in U:
                self.assertTrue(continuous_exact(x+u-D,n-1))
            self.assertFalse(continuous_exact(boundary+F(1,100),n))
            self.assertEqual(boundary,h)

    def test_nearest_nodes_have_false_negative(self):
        node=F(1,2)
        self.assertTrue(continuous_exact(node,2))
        self.assertEqual(snapped(node+F(1,4)-D),node)
        self.assertNotIn(node,nearest_layers(2)[-1])

    def test_outer_conservatism_not_same_as_actual_failure(self):
        for n,marked in enumerate(outer_layers(4)):
            self.assertEqual(max(x for x in marked if abs(x)<=3),F(n,2))
            for j in range(-16,33):
                x=F(j,8)
                if continuous_exact(x,n):
                    self.assertTrue(any(cell(c)[0]<=x<=cell(c)[1] for c in marked))
        self.assertIn(F(1),outer_layers(2)[-1])
        self.assertFalse(continuous_exact(F(1),2))

    def test_narrow_failure_interval_between_grid_centers(self):
        obstacle=(F(1,5),F(3,10))
        self.assertFalse(any(obstacle[0]<=p<=obstacle[1] for p in NODES))
        self.assertTrue(intersect(cell(F(0)),obstacle))
        self.assertTrue(intersect(cell(F(1,2)),obstacle))

    def test_inter_sample_witness(self):
        x=lambda t: 4*(t-F(1,2))**2-F(1,2)
        self.assertEqual((x(0),x(1)),(F(1,2),F(1,2)))
        self.assertEqual(x(F(1,2)),F(-1,2))


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        for n,(nearest,outer) in enumerate(zip(nearest_layers(4),outer_layers(4))):
            print(n,"center-only",max(nearest),"exact",F(n,4),
                  "outer marked center (local)",max(x for x in outer if abs(x)<=3))
    else:
        unittest.main()
