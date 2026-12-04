"""Synthetic candidate/clip/state ledger; no tools, interfaces or device I/O."""
from fractions import Fraction as F
from itertools import product
import unittest


def run(errors, kp, alpha, gamma, x, bounds, mode):
    lo,hi=bounds
    if (any(type(y) not in (F,int) for y in (*errors,kp,alpha,gamma,x,lo,hi))
        or min(kp,alpha,gamma)<0 or lo>=hi or mode not in ("none","conditional","back")):
        raise ValueError("rational contract")
    out=[]
    for e in errors:
        raw=kp*e+x
        adopted=max(lo,min(hi,raw))
        increment=alpha*e
        residual=adopted-raw
        change=increment
        if mode=="conditional" and increment*residual<0:
            change=0
        if mode=="back":
            change+=gamma*residual
        out.append((x,raw,adopted,increment,residual,x+change))
        x+=change
    return out


class Lab(unittest.TestCase):
    def test_gold(self):
        e=(2,2,0,-1,0)
        args=(1,1,F(1,2),0,(-1,1))
        expected={
            "none":(2,4,4,3,3),
            "conditional":(0,0,0,-1,-1),
            "back":(F(3,2),F(9,4),F(13,8),F(5,8),F(5,8)),
        }
        for mode,tail in expected.items():
            self.assertEqual(tuple(row[-1] for row in run(e,*args,mode)),tail)
        self.assertEqual(run((1,),*args,"conditional")[0][-1],1)
        self.assertEqual(run((-1,),1,1,1,3,(-1,1),"conditional")[0][-1],2)
        self.assertEqual(run((0,),0,0,3,2,(-1,1),"back")[0][-1],-1)
        for args in ((1,1,-1,0,(-1,1),"back"),
                     (1,1,1,0,(1,1),"none"),
                     (1,1,True,0,(-1,1),"back")):
            with self.assertRaises(ValueError):
                run((1,),*args)

    def test_independent_piecewise_equations(self):
        n=0
        for e,x,k,a,b,mode in product(range(-2,3),range(-3,4),(0,1,2),(0,1),
                          (0,F(1,2),1,3),("none","conditional","back")):
            lo,hi=-2,1
            raw=k*e+x
            if raw>hi:
                applied=hi
                next_x = (1-b)*x+(a-b*k)*e+b*hi if mode=="back" else (
                    x if mode=="conditional" and a*e>0 else x+a*e)
            elif raw<lo:
                applied=lo
                next_x = (1-b)*x+(a-b*k)*e+b*lo if mode=="back" else (
                    x if mode=="conditional" and a*e<0 else x+a*e)
            else:
                applied=raw
                next_x=x+a*e
            self.assertEqual(run((e,),k,a,b,x,(lo,hi),mode)[0],
                             (x,raw,applied,a*e,applied-raw,next_x))
            n+=1
        self.assertEqual(n,2520)

    def test_closed_constant_saturation(self):
        for gamma in (0,F(1,4),F(1,2),1):
            rows=run((2,)*8,1,1,gamma,0,(-1,1),"back")
            for k,row in enumerate(rows,1):
                ref=F(2-gamma)*sum((1-gamma)**j for j in range(k))
                self.assertEqual(row[-1],ref)
                self.assertEqual(row[2],1)


if __name__ == "__main__":
    unittest.main()
