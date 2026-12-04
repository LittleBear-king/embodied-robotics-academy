"""Exact scalar action-space examples; no environment or optimization."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


def reward(x,opt):
    return 1-(x-opt)**2


def grid(n):
    return tuple(F(k,n) for k in range(-n,n+1))


def best(n,opt):
    return max((reward(x,opt),x) for x in grid(n))


def nearest(n,opt):
    q=n*opt
    lower=q.numerator//q.denominator
    return F(lower+(q-lower>=F(1,2)),n)


def uniform_moment(a,b,opt):
    return 1-((a+b)/2-opt)**2-(b-a)**2/12


def uniform_integral(a,b,opt):
    def anti(x):
        return x-(x-opt)**3/3
    return (anti(b)-anti(a))/(b-a)


def interval(a,b,x,y):
    return max(F(0),min(b,y)-max(a,x))/(b-a)


def vector_support(n,d):
    # Restrict 2D toy policy to the explicit finite legal mask x+y <= 0.
    if d!=2:
        raise ValueError("mask is defined only for the toy two-coordinate case")
    return sum(x+y<=0 for x,y in product(grid(n),repeat=d))


def report():
    opt=F(3,10)
    coarse, ac=best(1,opt)
    fine, af=best(4,opt)
    path=F(1,4)*interval(F(1,10),F(1,2),F(3,10),F(1,2))
    return dict(actions=[str(ac),str(af)], best=[str(coarse),str(fine),"1"],
                uniform=str(uniform_moment(F(1,10),F(1,2),opt)),
                hybrid_mass=str(path), two_dim=[25,vector_support(2,2)],
                grid=6*9, uniform_grid=4*3*3)


class Test(unittest.TestCase):
    def test_nearest(self):
        for n,k in product(range(1,7),range(-4,5)):
            opt=F(k,4)
            v,x=best(n,opt)
            self.assertEqual(x,nearest(n,opt))
            self.assertEqual(v,reward(x,opt))
            self.assertLessEqual(1-v,F(1,4*n*n))

    def test_integral(self):
        for i,j,k in product(range(-2,2),range(1,4),range(-1,2)):
            a=F(i,4)
            b=a+F(j,4)
            mu=F(k,3)
            self.assertEqual(uniform_moment(a,b,mu),uniform_integral(a,b,mu))

    def test_hybrid(self):
        a,b=F(1,10),F(1,2)
        left=interval(a,b,a,F(3,10))
        right=interval(a,b,F(3,10),b)
        self.assertEqual((left,right),(F(1,2),F(1,2)))
        self.assertEqual(F(3,4)+F(1,4)*(left+right),1)
        self.assertEqual(report()["hybrid_mass"],"1/8")

    def test_2d_legal(self):
        for n in range(1,6):
            k=2*n+1
            self.assertEqual(vector_support(n,2),k*(k+1)//2)

    def test_example(self):
        self.assertEqual(report()["actions"],["0","1/4"])
        self.assertEqual(report()["best"],["91/100","399/400","1"])
        self.assertEqual(report()["uniform"],"74/75")
        self.assertEqual(report()["two_dim"],[25,15])

    def test_nested_vs_non_nested_grid(self):
        self.assertGreaterEqual(best(4,F(3,10))[0],best(2,F(3,10))[0])
        self.assertLess(best(3,F(1,2))[0],best(2,F(1,2))[0])


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
