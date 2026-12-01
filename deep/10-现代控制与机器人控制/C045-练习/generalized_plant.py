"""Synthetic weighted performance, no controller deployment or dependencies."""
import math
import sys
import unittest


def performance_column(w,a,b,c):
    s=1j*w
    g=1/(1+s)
    k=2
    error=1/(1+k*g)
    control=k*error
    position=g*control
    return a*error,b*control,c*position


def endpoint_squares(a,b,c):
    lam=a*a+4*b*b
    return (lam+4*c*c)/9,lam


def disturbance_matrix(w,a,b):
    s=1j*w
    g=1/(1+s)
    yrows=(1/(1+2*g),-2*g/(1+2*g))
    urows=(-2/(1+2*g),-2/(1+2*g))
    return tuple(a*v for v in yrows),tuple(b*v for v in urows)


def singular_peak_2x2(rows):
    (a,b),(c,d)=rows
    energy=sum(abs(v)**2 for v in (a,b,c,d))
    determinant=abs(a*d-b*c)**2
    return math.sqrt((energy+math.sqrt(max(0,energy**2-4*determinant)))/2)


def output(rows,w):
    return tuple(sum(a*b for a,b in zip(row,w)) for row in rows)


def norm(z):
    return math.sqrt(sum(abs(v)**2 for v in z))


class Evidence(unittest.TestCase):
    def test_distinct_weighted_extremes(self):
        for a,b,c in ((.5,.25,2),(1,.5,.25),(.6,.2,.5)):
            zero,tail=endpoint_squares(a,b,c)
            self.assertAlmostEqual(norm(performance_column(0,a,b,c))**2,zero)
            self.assertAlmostEqual(norm(performance_column(1e8,a,b,c))**2,tail)
            for w in (0,.1,1,10):
                x=w*w
                self.assertAlmostEqual(norm(performance_column(w,a,b,c))**2,
                                       (zero*9+tail*x)/(x+9))
        self.assertGreater(endpoint_squares(.5,.25,2)[0],1)
        self.assertGreater(endpoint_squares(1,.5,.25)[1],1)
        self.assertLess(max(endpoint_squares(.6,.2,.5)),1)

    def test_aggregate_can_fail_when_every_row_passes(self):
        a,b,c=.8,.4,.1
        for i in range(3):
            self.assertLess(max(abs(performance_column(w,a,b,c)[i])
                                for w in (0,1e8)),1)
        self.assertGreater(endpoint_squares(a,b,c)[1],1)

    def test_disturbance_positions_independent_equations(self):
        for omega in (0,.75,8):
            d,n=.8-.1j,.3+.2j
            g=1/(1+1j*omega)
            y,u=output(disturbance_matrix(omega,1,1),(d,n))
            self.assertAlmostEqual(y,g*u+d)
            self.assertAlmostEqual(u,-2*(y+n))

    def test_singular_value_vs_direction_and_frobenius(self):
        rows=((0,-0.0),(1,1))
        self.assertAlmostEqual(singular_peak_2x2(rows),math.sqrt(2))
        self.assertAlmostEqual(norm(output(rows,[1,0])),1)
        self.assertAlmostEqual(norm(output(rows,[2**-.5,2**-.5])),math.sqrt(2))
        a,b=.5,.25
        global_frob=max((5*a*a+8*b*b)/9,a*a+8*b*b)**.5
        for omega in (0,.1,.75,8,1e8):
            r=disturbance_matrix(omega,a,b)
            self.assertLessEqual(singular_peak_2x2(r),global_frob+1e-14)

    def test_same_dc_cancellation_is_not_a_robust_claim(self):
        self.assertAlmostEqual(performance_column(0,1,0,1)[0],1/3)
        self.assertAlmostEqual(performance_column(0,1,0,1)[2],2/3)
        # Changing the signs of disturbance/noise would change this witness.
        y,u=output(disturbance_matrix(0,1,1),(1,-1))
        self.assertAlmostEqual(y,1)
        self.assertAlmostEqual(u,0)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        for weights in ((.5,.25,2),(1,.5,.25),(.6,.2,.5),(.8,.4,.1)):
            x,y=endpoint_squares(*weights)
            print(weights,"DC",math.sqrt(x),"infinity",math.sqrt(y),
                  "norm",math.sqrt(max(x,y)))
    else:
        unittest.main()
