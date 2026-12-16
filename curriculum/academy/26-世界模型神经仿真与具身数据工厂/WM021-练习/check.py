"""WM021 fictional paper pixels, deterministic scalar toy only."""
from fractions import Fraction as Q
from itertools import product
from collections import defaultdict

def direct(markers, gain, offset, cap, bin_width, present):
    if not present:
        return None
    q=offset+gain*sum(markers,Q(0))/len(markers)
    return min(cap,max(Q(0),q))//bin_width

def compare_bins(markers, gain, offset, cap, bin_width, present):
    if not present:
        return None
    score=sum((gain*x+offset for x in markers),Q(0))/len(markers)
    return sum(score>=t for t in (k*bin_width for k in range(1,cap//bin_width+1)))

def require(ok):
    if not ok:
        raise RuntimeError("WM021 invariant failed")

def main():
    paper=(Q(0),Q(1,2),Q(1),Q(3,2))
    cnt=0
    for n in (1,2,3):
        for cells in product(paper,repeat=n):
            for g,b,c,w,u in product((Q(1,2),Q(1),Q(2)),(Q(-1,4),Q(0),Q(1,4)),(Q(1),Q(3,2)),(Q(1,4),Q(1,2)),(False,True)):
                require(direct(cells,g,b,c,w,u)==compare_bins(cells,g,b,c,w,u))
                cnt+=1
    outcomes=defaultdict(list)
    for pair in product(paper,repeat=2):
        outcomes[direct(pair,Q(1),Q(0),Q(1),Q(1,4),True)].append(pair)
    f=lambda u,v=True: direct(u,Q(1),Q(0),Q(1),Q(1,4),v)
    require(f((Q(0),Q(1)))==f((Q(1,2),Q(1,2)))==2)
    require(f((Q(1),))==f((Q(3,2),))==4)
    require(f((Q(0),),False) is None and f((Q(0),),True)==0)
    print("closed form / threshold scan:",cnt)
    print("observed code fiber sizes:", sorted((k,len(v)) for k,v in outcomes.items()))
    print("average collision, clipping collision, missing-not-zero: passed")
if __name__=="__main__":
    main()
