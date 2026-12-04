from itertools import product

KEY=("paper",3,7,2)
ROLES=("source","receipt","adoption","effect")
EXPECTED={
    "link":("source","receipt"),
    "adoption":("receipt","adoption"),
    "motion_witness":("adoption","effect"),
}

def check_claim(rows,kind,budget):
    a,b=EXPECTED[kind]
    found={}
    for key,role,stamp in rows:
        if key!=KEY or role not in (a,b):
            continue
        if stamp[0]>stamp[1] or role in found and found[role]!=stamp:
            return "CONFLICT"
        found[role]=stamp
    if a not in found or b not in found:
        return "UNKNOWN"
    alo,ahi=found[a]
    blo,bhi=found[b]
    if bhi<alo:
        return "CONFLICT"
    low,high=blo-ahi,bhi-alo
    if low<0:
        return "UNKNOWN"
    return "WITHIN" if high<=budget else "LATE" if low>budget else "UNKNOWN"

def review(rows, caps):
    return tuple(check_claim(rows,k,b) for k,b in zip(EXPECTED,caps))

def eq(a,b):
    if a!=b:
        raise AssertionError((a,b))

def main():
    key=KEY
    caps=(4,3,5)
    base=[(key,r,s) for r,s in zip(ROLES,((0,1),(3,4),(5,6),(9,10)))]
    eq(review(base,caps),("WITHIN","WITHIN","WITHIN"))
    eq(review(base[:2],caps),("WITHIN","UNKNOWN","UNKNOWN"))
    eq(review(base[:3],caps),("WITHIN","WITHIN","UNKNOWN"))
    eq(review(base[:-1]+[(key,"effect",(12,13))],caps),("WITHIN","WITHIN","LATE"))
    eq(review(base[:1]+[(key,"receipt",(5,5))]+base[2:],caps),("UNKNOWN","WITHIN","WITHIN"))
    eq(review(base[:1]+[(key,"receipt",(6,6)),(key,"adoption",(6,7)),(key,"effect",(8,10))],caps),("LATE","WITHIN","WITHIN"))
    eq(review(base[:-1]+[(("paper",2,7,2),"effect",(9,10))],caps),("WITHIN","WITHIN","UNKNOWN"))
    eq(review(base+[(key,"effect",(9,11))],caps),("WITHIN","WITHIN","CONFLICT"))
    eq(review(base[:-1]+[(key,"effect",(1,2))],caps),("WITHIN","WITHIN","CONFLICT"))
    eq(review(base[::-1],caps),("WITHIN","WITHIN","WITHIN"))
    eq(review(base+[base[-1]],caps),("WITHIN","WITHIN","WITHIN"))
    eq(review(base[:2]+base[-1:],caps),("WITHIN","UNKNOWN","UNKNOWN"))
    intervals=[(a,b) for a in range(5) for b in range(a,5)]
    n=0
    for kind,x,y,cutoff in product(EXPECTED,intervals,intervals,range(6)):
        possible={j-i for i in range(x[0],x[1]+1) for j in range(y[0],y[1]+1)}
        valid={v for v in possible if v>=0}
        eligible={v for v in valid if v<=cutoff}
        expected="CONFLICT" if not valid else "UNKNOWN" if possible!=valid else (
            "WITHIN" if eligible==valid else "LATE" if not eligible else "UNKNOWN")
        a,b=EXPECTED[kind]
        eq(check_claim([(key,a,x),(key,b,y)],kind,cutoff),expected)
        n+=1
    print(f"SYNTHETIC ONLY PASS: 12 fixed checks; {n} independent claim contrasts")
    print("Link passes with missing or late effect; effect passes with separately late link.")
    print("NO_REAL_WORLD_LINK_MOTION_OR_SAFETY_GUARANTEE")

if __name__=="__main__":
    main()
