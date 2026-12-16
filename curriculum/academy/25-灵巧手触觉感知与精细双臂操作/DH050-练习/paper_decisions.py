from itertools import product
import numpy as np

UN = None
BOOLS = tuple(product((0,1),repeat=4))
BASE=(1,1,1,1)
SINGLES=tuple(tuple(int(i!=j) for i in range(4)) for j in range(4))


def valid(row):
    return len(row)==4 and all(v is None or (type(v) is int and v in (0,1)) for v in row)


def rule(row):
    if not valid(row):
        return "reject"
    if 0 in row:
        return "fail"
    if UN in row:
        return "missing"
    return "pass"


def completions(row):
    if not valid(row):
        return "reject"
    rows=np.array(tuple(product(*[(0,1) if x is UN else (x,) for x in row])),dtype=bool)
    passes=rows.all(axis=1)
    if passes.all():
        return "pass"
    if not passes.any():
        return "fail"
    return "missing"


def need(ok,name):
    if not ok:
        raise RuntimeError(name)


def main():
    count=0
    for row in product((0,1,UN),repeat=4):
        need(rule(row)==completions(row),row)
        count+=1
    for j in range(4):
        witnesses=[(a,b) for a,b in product(BOOLS,repeat=2)
                   if sum(x!=y for x,y in zip(a,b))==1 and a[j]!=b[j] and rule(a)!=rule(b)]
        need(set(witnesses)=={(BASE,SINGLES[j]),(SINGLES[j],BASE)},("pair",j))
        dropped=lambda row,j=j: all(v for i,v in enumerate(row) if i!=j)
        need(dropped(BASE)==(rule(BASE)=="pass"),"baseline")
        need(dropped(SINGLES[j])!=(rule(SINGLES[j])=="pass"),"drop mutant")
    extra=lambda row: row==(0,0,0,0) or all(row)
    need(all(extra(row)==(rule(row)=="pass") for row in (BASE,*SINGLES)),"escaping mutant")
    need(extra((0,0,0,0))!=(rule((0,0,0,0))=="pass"),"extra test")
    fixed=(
        (BASE,"pass"),
        (SINGLES[3],"fail"),
        ((1,1,1,UN),"missing"),
        ((0,1,UN,1),"fail"),
        ((1,1,2,1),"reject"),
        ((1,1,1),"reject"),
        ((True,1,1,1),"reject"),
    )
    for row,want in fixed:
        need(rule(row)==completions(row)==want,row)
    print(f"paper only: {count} trivalent rows, 16 Boolean rows, {len(fixed)} fixed controls")
    print("four independent condition pairs and five artificial wrong rules checked")


if __name__ == "__main__":
    main()
