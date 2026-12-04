from fractions import Fraction as F
from itertools import product
from struct import pack,unpack
import unittest
from audit import bound,demo,draw_assignment,multiply_add,reduce32,rn32,threshold_interval,two


def native_packing_oracle(x):
    # For these finite dyadic witnesses, conversion to Python binary64 is exact.
    host=float(x)
    if F(host)!=x:
        raise ValueError("oracle requires an exactly represented binary64 input")
    return F(unpack(">f",pack(">f",host))[0])


class Verify(unittest.TestCase):
    def test_rounding_midpoints_and_integer_packing(self):
        n=0
        for e,j,sign in product(range(-10,11),(0,1,2,3,4),(-1,1)):
            unit=F(2)**(e-23)
            x=sign*(F(2)**e+F(2*j+1,2)*unit)
            expected=sign*(F(2)**e+(j+j%2)*unit)
            self.assertEqual(rn32(x),expected)
            self.assertEqual(rn32(x),native_packing_oracle(x))
            n+=1
        self.assertEqual(n,210)
        for i in range(-12,13):
            self.assertEqual(rn32(2**24+i),native_packing_oracle(2**24+i))

    def test_double_rounding_is_an_invalid_native_oracle_input(self):
        x=1+two(-24)+two(-55)
        self.assertEqual(rn32(x),1+two(-23))
        self.assertEqual(F(float(x)),1+two(-24))
        naive=F(unpack(">f",pack(">f",float(x)))[0])
        self.assertEqual(naive,1)
        with self.assertRaises(ValueError):
            native_packing_oracle(x)

    def test_multiply_add_independent_formula(self):
        for k in range(13,20):
            a,b=1+F(1,2**k),1-F(1,2**k)
            expected=F(-1,2**(2*k))
            self.assertEqual(multiply_add(a,b,-1,True),expected)
            self.assertEqual(multiply_add(a,b,-1,False),0)
            self.assertEqual(multiply_add(a,b,-1,True),native_packing_oracle(expected))
        self.assertEqual(demo()["separate_and_fused"],["0","-1/67108864"])

    def test_exact_sum_oracle_and_bound(self):
        values=(0,1,-1,2**24,-2**24)
        n=0
        for row in product(values,repeat=4):
            expected=sum(map(F,row))
            self.assertLessEqual(abs(reduce32(row)-expected),bound(row))
            native=F(row[0])
            for term in row[1:]:
                native=native_packing_oracle(native+term)
            self.assertEqual(reduce32(row),native)
            n+=1
        self.assertEqual(n,625)
        self.assertEqual(demo()["sum_left_vs_cancel_first_vs_rational"],["0","1","1"])
        self.assertEqual(demo()["permutation_counts"],{"0":2,"1":4})

    def test_threshold_endpoints(self):
        self.assertEqual(threshold_interval(F(1,2),0,F(1,2)),"not-above")
        self.assertEqual(threshold_interval(F(5001,10000),F(2,10000),F(1,2)),"unknown-crossing")
        self.assertEqual(threshold_interval(F(5003,10000),F(2,10000),F(1,2)),"above")
        self.assertEqual(demo()["decimal_point_one_binary64_ratio"],[3602879701896397,2**55])

    def test_event_assignment(self):
        self.assertEqual(draw_assignment(("x","y"),(1,9))["x"],1)
        self.assertEqual(draw_assignment(("y","x"),(1,9))["x"],9)
        self.assertEqual(demo()["same_draw_trace_event_physics"],[1,9])

    def test_bad_domain(self):
        for fn,args in ((rn32,(two(-127),)),(rn32,(two(128),)),
                        (reduce32,([],)),(threshold_interval,(0,-1,0)),
                        (draw_assignment,(("x","x"),(1,2))),(bound,([],))):
            with self.assertRaises(ValueError):
                fn(*args)


if __name__=="__main__":
    unittest.main()
