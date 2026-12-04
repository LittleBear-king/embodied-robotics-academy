from itertools import product


def observe(n, residue=None, anchor=None, bound=None, full=None):
    if n <= 0 or (residue is not None and not 0 <= residue < n):
        raise ValueError("invalid circle")
    if (anchor is None) != (bound is None) or (bound is not None and bound < 0):
        raise ValueError("invalid interval evidence")
    lo = None if bound is None else anchor-bound
    hi = None if bound is None else anchor+bound
    if full is not None:
        if ((residue is not None and full % n != residue)
                or (lo is not None and not lo <= full <= hi)):
            return 'conflict', None, None
        return 'exact', full % n, full
    if lo is None:
        return ('phase',residue,None) if residue is not None else ('unknown',None,None)
    first = lo if residue is None else lo + (residue-lo)%n
    last = hi if residue is None else hi-(hi-residue)%n
    if first > last:
        return 'conflict',None,None
    if first == last:
        return 'exact',first%n,first
    if residue is not None:
        return 'phase',residue,None
    return 'bounded',None,None


def delta(left, right):
    epoch1,c1=left
    epoch2,c2=right
    return c2-c1 if epoch1==epoch2 else None


def brute(n, r, a, b):
    xs=[x for x in range(a-b,a+b+1) if r is None or (x-r)%n==0]
    if not xs:
        return 'conflict',None,None
    if len(xs)==1:
        return 'exact',xs[0]%n,xs[0]
    return ('phase',r,None) if r is not None else ('bounded',None,None)


def check(actual,expected):
    if actual != expected:
        raise AssertionError((actual,expected))


if __name__=='__main__':
    check(observe(8),('unknown',None,None))
    check(observe(8,residue=2),('phase',2,None))
    check(observe(8,residue=2,anchor=9,bound=2),('exact',2,10))
    check(observe(8,residue=2,anchor=6,bound=4),('phase',2,None))
    check(observe(8,residue=2,anchor=6,bound=3),('conflict',None,None))
    check(observe(8,residue=2,full=-6),('exact',2,-6))
    check(observe(8,residue=2,full=9),('conflict',None,None))
    check(observe(8,anchor=9,bound=0),('exact',1,9))
    check(delta(('before',11),('after',0)),None)
    check(delta(('after',0),('after',3)),3)
    for args in ((0,), (8,8), (8,-1), (8,2,9,-1), (8,2,9,None)):
        try:
            observe(*args)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid evidence accepted")
    check(observe(8,residue=2,anchor=9,bound=2,full=18),('conflict',None,None))
    check(observe(8,residue=2,anchor=17,bound=2),('exact',2,18))
    count=0
    for n,a,b in product(range(2,13),range(-20,21),range(15)):
        for r in (None,*range(n)):
            check(observe(n,r,a,b),brute(n,r,a,b))
            count += 1
    print("fixed knowledge cases passed; independent sets:",count)
