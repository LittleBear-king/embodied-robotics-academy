"""Offline binary64 classroom reductions, no device use."""
from fractions import Fraction as Q
from itertools import product
from math import isfinite
from sys import float_info

def leaves(tree):
    if type(tree) is int:
        yield tree
    else:
        for child in tree:
            yield from leaves(child)

def native(tree, xs):
    if type(tree) is int:
        return xs[tree]
    a,b=tree
    return native(a,xs)+native(b,xs)

def reference(tree, xs):
    if type(tree) is int:
        return Q(xs[tree]),Q(0),Q(0)
    a,b=tree
    ra,ea,ba=reference(a,xs)
    rb,eb,bb=reference(b,xs)
    ideal=ra+rb
    rounded=Q(float(ideal))
    local=rounded-ideal
    return rounded,ea+eb+local,ba+bb+abs(local)

def report(xs, tree, at=Q(0), rt=Q(0)):
    if any(type(x) is not float or not isfinite(x) for x in xs):
        raise ValueError("finite binary64 teaching inputs only")
    if sorted(leaves(tree)) != list(range(len(xs))):
        raise ValueError("leaves must match input indices exactly")
    y=Q(native(tree,xs))
    r,signed,budget=reference(tree,xs)
    exact=sum(map(Q,xs),Q(0))
    if y!=r or y-exact!=signed or abs(y-exact)>budget:
        raise AssertionError("reference or budget mismatch")
    return y,exact,budget,abs(y-exact)<=at+rt*abs(exact)

def main():
    if (float_info.radix,float_info.mant_dig)!=(2,53):
        raise SystemExit("requires binary64 Python float")
    b=float(2**53)
    left=((0,1),2)
    right=(0,(1,2))
    tree=((0,1),(2,3))
    vectors=(-b,-2.,-1.,0.,1.,2.,b)
    cases=0
    for xs in product(vectors,repeat=4):
        for t in (tree,(((0,1),2),3),(0,(1,(2,3))),((0,3),(1,2))):
            report(xs,t)
            cases+=1
    x=(b,1.,-b)
    l=report(x,left)
    r=report(x,right)
    good=report(x,((0,2),1))
    if (l,r,good)!=((0,1,1,False),(1,1,0,True),(1,1,0,True)):
        raise AssertionError("hand-worked cancellation")
    if not report(x,left,at=Q(1))[-1]:
        raise AssertionError("inclusive boundary")
    for bad in ((0,(0,2)),(0,1)):
        try:
            report(x,bad,Q(10**6))
        except ValueError:
            pass
        else:
            raise AssertionError("loose tolerance masked bad identity")
    try:
        report((float("nan"),1.),(0,1))
    except ValueError:
        pass
    else:
        raise AssertionError("NaN accepted")
    print("exact tree cases:",cases)
    print("left, right, cancel-first values:",l[0],r[0],good[0])
    print("exact total, left budget:",l[1],l[2])
    print("inclusive threshold, identity and nonfinite checks: passed")

if __name__=="__main__":
    main()
