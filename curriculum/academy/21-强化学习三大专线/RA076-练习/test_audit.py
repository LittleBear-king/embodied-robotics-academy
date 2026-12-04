from fractions import Fraction as F
from itertools import product
import unittest
from audit import integrate, identified_bounds, integrate_pointwise_iqm, report


def unit_midpoints(y0,y1,y2):
    # Independent hand coefficients for widths 2 then 3, with five unit midpoints.
    return (3*y0+y1)/F(4)+(y0+3*y1)/F(4)+sum(
        ((6-j)*y1+j*y2)/F(6) for j in (1,3,5))


class Verify(unittest.TestCase):
    def test_hand_report(self):
        self.assertEqual(report(),{
            "early_late_area":["68","40"],"early_late_final":["4","9"],
            "triangle_same_area":["40","40"],"triangle_node_means":["8/3","44/15"],
            "rule_reverses":["5","4","0"],
            "gap_average_bounds_width":["12/5","32/5","4"],
            "iqm_of_areas_vs_area_of_iqm":["5/2","5/4"]})

    def test_midpoint_grid(self):
        count=0
        for x,y,z in product(range(-3,4),repeat=3):
            c=[(0,x),(2,y),(5,z)]
            self.assertEqual(integrate(c,0,5),unit_midpoints(x,y,z))
            self.assertEqual(integrate(c,0,5,"left"),2*x+3*y)
            self.assertEqual(integrate(c,1,4),F(x+3*y,4)+F(8*y+4*z,6))
            count+=1
        self.assertEqual(count,343)

    def test_budget_axis_and_probability_identity(self):
        c=[(0,1),(1,0),(3,2),(5,3)]
        scaled=[(2*x+3,y) for x,y in c]
        self.assertEqual(integrate(scaled,3,13),2*integrate(c,0,5))
        self.assertEqual(integrate(c,0,5)/5,
                         (F(1,2)+F(2)+F(5))/5)

    def test_gap_extreme_completions_as_rectangles(self):
        p=[[(0,4),(4,4)],[(8,4),(10,4)]]
        lower,upper,gap=identified_bounds(p,0,10,0,10)
        vals=[F(4*4+4*z+2*4,10) for z in range(11)]
        self.assertEqual((lower,upper,gap),(min(vals),max(vals),4))
        self.assertEqual(identified_bounds(p,3,9,0,10),(F(4,3),F(8),4))

    def test_tent_area_family(self):
        for size in range(1,11):
            for cross in (F(1,4),F(1,3),F(3,4)):
                p=[[(0,0),(1,0)],[(0,0),(1,size/cross)],
                   [(0,size/(1-cross)),(1,0)],[(0,0),(1,0)]]
                # Pointwise middle-two curve is a tent of height size/2.
                self.assertEqual(integrate_pointwise_iqm(p,0,1),F(size,4))
                self.assertEqual(integrate_pointwise_iqm(p[::-1],0,1),F(size,4))

    def test_fail_closed(self):
        checks=((integrate, ([(0,1),(0,2)],0,1)),(integrate, ([(0,1),(2,2)],-1,1)),
                (integrate, ([(0,1),(2,2)],0,1,"guess")),
                (identified_bounds, ([[(0,0),(2,1)],[(1,1),(4,2)]],0,4,0,10)),
                (identified_bounds, ([[(0,20),(4,0)]],0,4,0,10)),
                (integrate_pointwise_iqm, ([[(0,0),(1,1)]]*4,0,2)))
        for fn,args in checks:
            with self.assertRaises(ValueError):
                fn(*args)


if __name__=="__main__":
    unittest.main()
