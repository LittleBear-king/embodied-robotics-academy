"""All cards are literal synthetic metadata, no file/device/network reads."""
from itertools import product

ROLE=("clock","wish","seen")

def must(ok,detail):
    if not ok:
        raise SystemExit(str(detail))

def suitable(row,lo,hi):
    slot,era,role,frozen,qualified=row
    return lo<=slot<=hi and era=="A" and role in ROLE and frozen and qualified

def row_id(row):
    return row[0],row[2]

def classify(rows,lo,hi):
    all_required={(idx,role) for idx in range(lo,hi+1) for role in ROLE}
    keep=[row_id(row) for row in rows if suitable(row,lo,hi)]
    return tuple((k,"missing" if keep.count(k)==0 else "unique" if keep.count(k)==1 else "duplicate")
                 for k in sorted(all_required))

def oracle(rows,lo,hi):
    out=[]
    for idx,role in product(range(lo,hi+1),ROLE):
        witnesses=tuple(row for row in rows if row==(idx,"A",role,True,True))
        n=len(witnesses)
        out.append(((idx,role),("missing","unique")[n] if n < 2 else "duplicate"))
    return tuple(sorted(out))

def main():
    good=tuple((i,"A",r,True,True) for i,r in product(range(2,4),ROLE))
    extra=((3,"B","seen",True,True),(3,"A","seen",True,False),
           (1,"A","seen",True,True),(2,"A","clock",False,True))
    paper=good[:-1]  # slot 3's 'seen' witness is genuinely absent
    out=classify(paper+extra,2,3)
    must(tuple((i,r) for (i,r),v in out if v=="missing")==((3,"seen"),),out)
    must(classify(paper+extra+(paper[0],),2,3)[0][1]=="duplicate","duplicate")
    n=0
    for multiplicity in product(range(3),repeat=len(good)):
        rows=tuple(row for row,k in zip(good,multiplicity) for _ in range(k))+extra
        for lo,hi in ((2,2),(2,3),(3,3),(1,4)):
            expected=oracle(rows,lo,hi)
            must(classify(rows,lo,hi)==expected==classify(tuple(reversed(rows)),lo,hi),rows)
            n+=1
    print("fixed_window=[2,3] missing=(3,seen) duplicates_not_coverage=yes")
    print(f"independent_manifest_windows={n}")

if __name__=="__main__":
    main()
