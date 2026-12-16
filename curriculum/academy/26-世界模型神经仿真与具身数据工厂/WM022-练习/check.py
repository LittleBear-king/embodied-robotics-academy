"""WM022 invented paper strips, independent exact interval/cell routes."""
from fractions import Fraction as Q
from itertools import product

def validate(p,q):
    if any(a>=b or z<=0 for a,b,z in (p,q)):
        raise ValueError("nonempty paper strips and positive rank labels required")

def interval(p,q):
    validate(p,q)
    a,b,z=p
    c,d,w=q
    length=max(0,min(b,d)-max(a,c))
    if length==0:
        return 0,b-a,d-c,"disjoint"
    if z==w:
        return length,b-a-length,d-c-length,"tie"
    if z<w:
        return length,b-a,d-c-length,"p-front"
    return length,b-a-length,d-c,"q-front"

def scan(p,q):
    validate(p,q)
    wins=[0,0]
    overlaps=set()
    start=min(p[0],q[0]); stop=max(p[1],q[1])
    common=0
    for x in range(start,stop):
        cover=[(z,i) for i,(a,b,z) in enumerate((p,q)) if a<=x<b]
        if not cover:
            continue
        least=min(z for z,_ in cover)
        front=[i for z,i in cover if z==least]
        if len(front)==1:
            wins[front[0]]+=1
        if len(cover)==2:
            common+=1
            overlaps.add("tie" if len(front)==2 else ("p-front" if front[0]==0 else "q-front"))
    if not overlaps:
        overlaps.add("disjoint")
    if len(overlaps)!=1:
        raise RuntimeError("non-constant front on common cells")
    return common,*wins,overlaps.pop()

def require(ok):
    if not ok:
        raise RuntimeError("WM022 invariant failed")

def main():
    strips=[(a,b,z) for a,b,z in product(range(6),range(6),(Q(1,2),Q(1),Q(3,2))) if a<b]
    for p,q in product(strips,repeat=2):
        require(interval(p,q)==scan(p,q))
    require(interval((0,2,Q(1)),(2,4,Q(1)))==(0,2,2,"disjoint"))
    require(interval((0,3,Q(1)),(1,3,Q(1)))==(2,1,0,"tie"))
    near=(0,4,Q(1,2)); far=(1,3,Q(3,2))
    require(interval(near,far)==(2,4,0,"p-front"))
    print("exact interval / scan cases:",len(strips)**2)
    print("same-depth overlap: tie; endpoints touching: disjoint")
    print("fully hidden strip still exists:",interval(near,far))

if __name__=="__main__":
    main()
