from itertools import product


def displacement(period, old, new, lo, hi, same_identity=True):
    if period < 2 or not 0 <= old < period or not 0 <= new < period:
        raise ValueError("invalid phase")
    if (lo is None) != (hi is None) or (lo is not None and lo > hi):
        raise ValueError("invalid bound")
    if not same_identity:
        return 'incomparable',None
    if lo is None:
        return 'unknown',None
    d = new-old
    first = lo+(d-lo)%period
    if first > hi:
        return 'inconsistent',None
    if first+period <= hi:
        return 'ambiguous',None
    return 'unique',first


def brute(period,old,new,lo,hi):
    allowed = [d for d in range(lo,hi+1) if (old+d)%period == new]
    return ('inconsistent',None) if not allowed else (
        ('ambiguous',None) if len(allowed)>1 else ('unique',allowed[0]))


def expect(actual,wanted):
    if actual != wanted:
        raise AssertionError((actual,wanted))


if __name__ == '__main__':
    for row, answer in (
        ((8,7,1,-3,3),('unique',2)),
        ((8,1,7,-3,3),('unique',-2)),
        ((8,0,4,-4,4),('ambiguous',None)),
        ((8,0,4,-3,3),('inconsistent',None)),
        ((8,0,4,0,4),('unique',4)),
        ((8,0,0,8,8),('unique',8)),
        ((8,7,1,-9,-1),('unique',-6)),
        ((7,0,4,-3,3),('unique',-3)),
        ((8,7,1,None,None),('unknown',None)),
        ((8,7,1,-3,3,False),('incomparable',None)),
    ):
        expect(displacement(*row),answer)
    for bad in ((1,0,0,0,0),(8,8,0,0,0),(8,0,-1,0,0),(8,0,0,1,0),(8,0,0,None,0)):
        try:
            displacement(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError(('invalid accepted',bad))
    path = (7,1,3,5,7)
    spans = [displacement(8,a,b,-3,3) for a,b in zip(path,path[1:])]
    expect(spans,[('unique',2)]*4)
    expect(sum(v for _,v in spans),8)
    expect(displacement(8,1,5,-6,6),('ambiguous',None))
    expect(displacement(8,0,2,-3,3),displacement(8,7,1,-3,3))
    expect(displacement(8,7,1,5,11),('unique',10))
    count=0
    for n,lo,span in product(range(2,11),range(-11,12),range(14)):
        hi=lo+span
        for a,b in product(range(n),repeat=2):
            expect(displacement(n,a,b,lo,hi),brute(n,a,b,lo,hi))
            count+=1
    print("fixed signed, half-turn, missing and epoch cases passed")
    print("independent finite-set cases:",count)
