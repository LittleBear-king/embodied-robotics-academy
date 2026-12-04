from dataclasses import dataclass,replace
from itertools import product

@dataclass(frozen=True)
class Item:
    key: tuple
    sample: object
    served: int
    value: int
    duplicate: bool=False

def assess(item, key, use, limit):
    if item.key!=key:
        return "WRONG_SCOPE",None
    if item.served>use:
        return "NOT_AVAILABLE",None
    if item.sample is None:
        return "UNPROVEN",None
    start,end=item.sample
    if start>end or start>item.served:
        return "CONFLICT",None
    if end>item.served:
        return "UNPROVEN",None
    age=(use-end,use-start)
    if age[1]<=limit:
        return "FRESH_AT_USE",age
    if age[0]>limit:
        return "STALE_AT_USE",age
    return "AGE_UNPROVEN",age

def eq(a,b):
    if a!=b:
        raise AssertionError((a,b))

def main():
    key=("paint",7,3)
    base=Item(key,(10,10),14,8)
    eq(assess(base,key,15,5),("FRESH_AT_USE",(5,5)))
    replay=replace(base,served=22,duplicate=True)
    eq(assess(replay,key,23,5),("STALE_AT_USE",(13,13)))
    eq(assess(replace(replay,sample=(21,21),duplicate=False),key,23,5),("FRESH_AT_USE",(2,2)))
    eq(assess(replace(replay,sample=(17,19)),key,23,5),("AGE_UNPROVEN",(4,6)))
    eq(assess(replace(replay,sample=(18,19)),key,23,5),("FRESH_AT_USE",(4,5)))
    eq(assess(replace(replay,sample=None),key,23,5),("UNPROVEN",None))
    eq(assess(replace(replay,key=("paint",6,3)),key,23,5),("WRONG_SCOPE",None))
    eq(assess(replay,key,21,5),("NOT_AVAILABLE",None))
    eq(assess(replace(replay,sample=(23,23)),key,24,5),("CONFLICT",None))
    eq(assess(replace(replay,sample=(21,23)),key,24,5),("UNPROVEN",None))
    eq(assess(replace(replay,sample=(21,20)),key,24,5),("CONFLICT",None))
    eq(assess(replace(replay,duplicate=False),key,23,5),("STALE_AT_USE",(13,13)))
    n=0
    for lo,hi,served,use,limit in product(range(7),range(7),range(7),range(8),range(5)):
        times=set(range(lo,hi+1))
        ages={use-t for t in times}
        good={x for x in ages if x<=limit}
        if served>use:
            expected=("NOT_AVAILABLE",None)
        elif not times or min(times)>served:
            expected=("CONFLICT",None)
        elif any(t>served for t in times):
            expected=("UNPROVEN",None)
        else:
            expected=("FRESH_AT_USE" if good==ages else "STALE_AT_USE" if not good else "AGE_UNPROVEN",(min(ages),max(ages)))
        eq(assess(Item(key,(lo,hi),served,8),key,use,limit),expected)
        n+=1
    print(f"SYNTHETIC ONLY PASS: 12 fixed checks; {n} independent age contrasts")
    print("Same value 8: origin 10 replayed at 22 -> age 13 at use 23; new origin 21 -> age 2")

if __name__=="__main__":
    main()
