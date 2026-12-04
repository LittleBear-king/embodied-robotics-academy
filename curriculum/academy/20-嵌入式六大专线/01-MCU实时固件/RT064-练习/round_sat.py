"""Paper quantizer with exact rationals. No real data, devices, or target build."""
from fractions import Fraction as F
from math import floor, trunc, ceil
from itertools import product
import sys

MODES=("nearest-even","nearest-away","toward-zero","floor")


def quant(x,mode,bits):
    q,r=divmod(x.numerator,x.denominator)
    if mode=="floor":
        rounded=q
    elif mode=="toward-zero":
        rounded=q+int(x<0 and r!=0)
    else:
        cmp=2*r-x.denominator
        policy=(q%2==1) if mode=="nearest-even" else x>=0
        rounded=q+int(cmp>0 or (cmp==0 and policy))
    lo,hi=-(1<<(bits-1)),(1<<(bits-1))-1
    bound=min(hi,max(lo,rounded))
    return rounded,bound,("low" if rounded<lo else "high" if rounded>hi else "none")


def oracle(x,mode,bits):
    if mode=="nearest-even":
        q=round(x)
    elif mode=="nearest-away":
        q=min((floor(x),ceil(x)),key=lambda t:(abs(t-x),-abs(t)))
    elif mode=="toward-zero":
        q=trunc(x)
    else:
        q=floor(x)
    lo,hi=-(1<<(bits-1)),(1<<(bits-1))-1
    if q<lo:
        return q,lo,"low"
    if q>hi:
        return q,hi,"high"
    return q,q,"none"


def check(a,b):
    if a!=b:
        raise AssertionError((a,b))


def main():
    fixed=(
      (F(1,2),"nearest-even",4,(0,0,"none")),
      (F(-1,2),"nearest-away",4,(-1,-1,"none")),
      (F(-3,2),"nearest-even",4,(-2,-2,"none")),
      (F(-3,2),"toward-zero",4,(-1,-1,"none")),
      (F(-3,2),"floor",4,(-2,-2,"none")),
      (F(15,2),"nearest-even",4,(8,7,"high")),
      (F(-17,2),"nearest-even",4,(-8,-8,"none")),
      (F(-17,2),"nearest-away",4,(-9,-8,"low")),
      (F(29,4),"nearest-even",4,(7,7,"none")),
    )
    for x,m,b,w in fixed:
        check(quant(x,m,b),w)
        check(oracle(x,m,b),w)
    n=0
    for i,d,m,b in product(range(-2048,2049),(2,4,5,7),MODES,(4,8,12)):
        x=F(i,d)
        check(quant(x,m,b),oracle(x,m,b))
        n+=1
    print(f"{len(fixed)} anchors; {n} independent exact comparisons")
    if "report" in sys.argv:
        for x,m,b,w in fixed:
            print(x,m,b,*w)


if __name__=="__main__":
    main()
