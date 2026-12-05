"""Inert paper event tags, not an ingestion tool or actual data."""
from itertools import permutations,product

def must(ok,detail):
    if not ok:
        raise SystemExit(str(detail))

def ranked(a,b):
    order=lambda xs: tuple(sorted(range(len(xs)),key=lambda i:(xs[i],i)))
    return tuple(sorted(zip(order(a),order(b))))

def exhaustive(a,b):
    # A comparison of sorted receive ranks defines the classroom heuristic.
    less_a={(i,j) for i,j in permutations(range(len(a)),2) if (a[i],i)<(a[j],j)}
    less_b={(i,j) for i,j in permutations(range(len(b)),2) if (b[i],i)<(b[j],j)}
    agree=[tuple(enumerate(p)) for p in permutations(range(len(b)))
           if {(p[i],p[j]) for i,j in less_a}==less_b]
    must(len(agree)==1,(a,b,agree))
    return agree[0]

def status(x,y):
    if x is None or y is None:
        return "unknown"
    return "consistent" if x==y else "contradicted"

def main():
    t=(1,6); a=(8,10); b=(10,8)
    wrong=ranked(a,b)
    good=((0,0),(1,1))
    must(wrong==((0,1),(1,0)),wrong)
    must(tuple(b[j]-a[i] for i,j in wrong)==(0,0),"masked arrival")
    must(tuple(t[j]-t[i] for i,j in wrong)==(5,-5),"source")
    must(tuple(t[j]-t[i] for i,j in good)==(0,0),"reference")
    must(status(("paper",0),("paper",1))=="contradicted","ids")
    must(status(("paper",0),None)=="unknown","missing authority")
    n=0
    for la,lb in product(product(range(3),repeat=3),repeat=2):
        p=ranked(la,lb)
        must(p==exhaustive(la,lb),(la,lb,p))
        must(sorted(j for _,j in p)==[0,1,2],"one-to-one")
        n+=1
    print("arrival_ranked=((0,1),(1,0)) arrival_residual=(0,0) source_residual=(5,-5)")
    print("identity_pair=((0,0),(1,1)) source_residual=(0,0) no_witness=unknown")
    print(f"independent_three_card_tables={n}")

if __name__=="__main__":
    main()
