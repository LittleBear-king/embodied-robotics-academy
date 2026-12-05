"""Synthetic integer knobs and paper drawings, no hardware or model."""
from itertools import product

def must(ok,detail):
    if not ok:
        raise SystemExit(str(detail))

def forward(q):
    u,v,w=q
    return u+v,v+w

def fiber(s,t,m):
    low=max(0,s-m,t-m)
    high=min(m,s,t)
    return tuple(sorted((s-v,v,t-v) for v in range(low,high+1)))

def main():
    correct=fiber(3,4,3)
    must(correct==((0,3,1),(1,2,2),(2,1,3)),"fiber")
    must([q for q in correct if q[0]-q[2]==-1]==list(correct),"redundant")
    must([q for q in correct if q[1]==2]==[(1,2,2)],"independent")
    must(fiber(0,6,3)==(),"unreachable")
    tested=0
    for m in range(7):
        actual={}
        for q in product(range(m+1),repeat=3):
            actual.setdefault(forward(q),[]).append(q)
        for s,t in product(range(-1,2*m+2),repeat=2):
            pred=fiber(s,t,m)
            must(pred==tuple(actual.get((s,t),())),(s,t,m))
            must(pred==tuple(sorted((w,v,u) for u,v,w in fiber(t,s,m))),"mirror")
            tested+=1
    # Distinct rules select different witnesses without changing the drawing.
    must(min(correct,key=lambda q:sum(q))==(0,3,1),"sum")
    must(min(correct,key=lambda q:sum((x-y)**2 for x,y in zip(q,(2,0,3))))==(2,1,3),"paper distance")
    print("fiber=((0,3,1),(1,2,2),(2,1,3)) redundant=3 independent=1")
    print("unreachable=(0,6) sum=(0,3,1) nearest=(2,1,3)")
    print(f"independent_targets={tested}")

if __name__=="__main__":
    main()
