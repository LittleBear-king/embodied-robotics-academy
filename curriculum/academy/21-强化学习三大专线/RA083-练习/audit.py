"""Rationally emulate specified normal binary32 operations; no accelerator used."""
from fractions import Fraction as F
from itertools import permutations
import json


def two(e):
    return F(2)**e


def rn32(value):
    """Nearest-even binary32 on exact rational normal-range values, plus positive zero."""
    x=F(value)
    if not x:
        return F(0)
    sign=1 if x>0 else -1
    x=abs(x)
    e=x.numerator.bit_length()-x.denominator.bit_length()
    if x<two(e):
        e-=1
    if not -126<=e<=127:
        raise ValueError("toy only admits exact zero or normal-range finite values")
    quantum=two(e-23)
    q=x/quantum
    k,r=divmod(q.numerator,q.denominator)
    if 2*r>q.denominator or (2*r==q.denominator and k%2):
        k+=1
    y=k*quantum
    if y>=two(128):
        raise ValueError("rounded result overflows toy normal range")
    return sign*y


def reduce32(values):
    xs=list(values)
    if not xs:
        raise ValueError("empty reduction")
    total=rn32(xs[0])
    for v in xs[1:]:
        total=rn32(total+rn32(v))
    return total


def multiply_add(a,b,c,fused):
    a,b,c=tuple(map(rn32,(a,b,c)))
    return rn32(a*b+c) if fused else rn32(rn32(a*b)+c)


def threshold_interval(y,err,threshold):
    y,err,t=map(F,(y,err,threshold))
    if err<0:
        raise ValueError("uncertainty radius must be nonnegative")
    if y-err>t:
        return "above"
    elif y+err<=t:
        return "not-above"
    return "unknown-crossing"


def draw_assignment(order,pool):
    if len(order)!=len(pool) or len(set(order))!=len(order):
        raise ValueError("need one draw for each distinct event")
    return dict(zip(order,pool))


def bound(values):
    xs=list(map(F,values))
    u=two(-24)
    if not xs or (len(xs)-1)*u>=1:
        raise ValueError("need nonempty input and (n-1)*u<1")
    return (len(xs)-1)*u/(1-(len(xs)-1)*u)*sum(map(abs,xs))


def demo():
    big=2**24
    terms=[big,1,-big]
    counts={}
    for seq in permutations(terms):
        k=str(reduce32(seq))
        counts[k]=counts.get(k,0)+1
    a,b=1+two(-13),1-two(-13)
    first=draw_assignment(("physics","style"),(1,9))
    second=draw_assignment(("style","physics"),(1,9))
    return {
        "decimal_point_one_binary64_ratio":list((0.1).as_integer_ratio()),
        "sum_left_vs_cancel_first_vs_rational":[str(x) for x in
                                               (reduce32(terms),reduce32((big,-big,1)),sum(terms))],
        "permutation_counts":counts,
        "separate_and_fused":[str(multiply_add(a,b,-1,flag)) for flag in (False,True)],
        "branch_with_nonzero_radius":[threshold_interval(F(5001,10000),F(2,10000),F(1,2)),
                                      threshold_interval(F(5003,10000),F(2,10000),F(1,2))],
        "same_draw_trace_event_physics":[first["physics"],second["physics"]],
        "scope":"pure rational arithmetic and host scalar examples; no simulation training devices or network",
    }


if __name__=="__main__":
    print(json.dumps(demo(),ensure_ascii=False,sort_keys=True))
