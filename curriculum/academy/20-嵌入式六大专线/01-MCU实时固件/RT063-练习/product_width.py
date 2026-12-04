"""Exact synthetic arithmetic. No compilation, external data, I/O, or devices."""
from fractions import Fraction
from itertools import product
import sys


def fits(n,bits):
    return -(1<<(bits-1))<=n<(1<<(bits-1))


def staged(a,b,f1,f2,target,work_bits,out_bits):
    p=a*b
    if not fits(p,work_bits):
        return ("work-overflow",p,None)
    move=f1+f2-target
    q=round(Fraction(p,1<<move)) if move>=0 else p*(1<<-move)
    return ("ok" if fits(q,out_bits) else "output-overflow",p,q)


def magnitude_product(a,b):
    u,v=abs(a),abs(b)
    acc=sum(u<<k for k in range(v.bit_length()) if (v>>k)&1)
    return -acc if (a<0)!=(b<0) else acc


def oracle(a,b,f1,f2,target,work_bits,out_bits):
    p=magnitude_product(a,b)
    max_positive=(1<<(work_bits-1))-1
    if p>max_positive or -p>max_positive+1:
        return ("work-overflow",p,None)
    physical=Fraction(a,1<<f1)*Fraction(b,1<<f2)
    q=round(physical*(1<<target))
    return ("ok" if fits(q,out_bits) else "output-overflow",p,q)


def check(got,want):
    if got!=want:
        raise AssertionError((got,want))


def main():
    fixed=[
        ((50000,50000,16,16,16,32,32),("work-overflow",2500000000,None)),
        ((50000,50000,16,16,16,64,32),("ok",2500000000,38147)),
        ((-50000,50000,16,16,16,64,32),("ok",-2500000000,-38147)),
        ((-32768,-32768,15,15,15,32,16),("output-overflow",1073741824,32768)),
        ((-32768,32767,15,15,15,32,16),("ok",-1073709056,-32767)),
        ((1,3,1,1,1,8,8),("ok",3,2)),
    ]
    for a,w in fixed:
        check(staged(*a),w)
        check(oracle(*a),w)
    deck=(-50000,-32768,-129,-1,0,1,2,127,32767,50000)
    n=0
    for args in product(deck,deck,(0,4,15,16),(0,4,15,16),(0,8,15,16),
                        (16,32,64),(8,16,32)):
        check(staged(*args),oracle(*args))
        n+=1
    print(f"{len(fixed)} fixed cases; {n} exact independent comparisons")
    if "report" in sys.argv:
        for _,w in fixed:
            print(*w)


if __name__=="__main__":
    main()
