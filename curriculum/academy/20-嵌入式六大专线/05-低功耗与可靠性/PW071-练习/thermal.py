"""Static synthetic thermal mathematics; does not observe any real hardware."""
from fractions import Fraction as Q
from itertools import product

def analytic(g,h,a,b,p):
    total=g+h
    if not total:
        return ("no-balance" if p else "no-unique",)
    base=(g*a+h*b)/total
    step=p/total
    x=base+step
    return ("resolved",base,step,x,g*(x-a),h*(x-b))

def independent(g,h,a,b,p):
    def flow(t):
        return (t-a)*g, (t-b)*h
    def crossing(load):
        residual_at_zero=sum(flow(Q(0)))-load
        residual_at_one=sum(flow(Q(1)))-load
        if residual_at_one==residual_at_zero:
            return "no-balance" if residual_at_zero else "no-unique"
        return -residual_at_zero/(residual_at_one-residual_at_zero)
    x=crossing(p)
    if isinstance(x,str):
        return (x,)
    base=crossing(Q(0))
    return ("resolved",base,x-base,x,*flow(x))

def verify(ok, review):
    if not ok:
        raise RuntimeError(review)

def main():
    anchors=(
       ((1,0,20,99,4),("resolved",20,4,24,4,0)),
       ((0,0,20,99,0),("no-unique",)),
       ((0,0,20,99,2),("no-balance",)),
       ((1,3,24,20,8),("resolved",21,2,23,-1,9)),
       ((1,3,20,20,12),("resolved",20,3,23,3,9)),
       ((1,1,22,18,0),("resolved",20,0,20,-2,2)),
       ((1,2,20,20,1),("resolved",20,Q(1,3),Q(61,3),Q(1,3),Q(2,3))),
    )
    for args,answer in anchors:
        params=tuple(map(Q,args))
        verify(analytic(*params)==independent(*params)==answer,("anchor",args))
    count=0
    for g,h,a,b,p in product((0,1,2,4),(0,1,2,4), range(17,23),range(17,23),range(9)):
        args=tuple(map(Q,(g,h,a,b,p)))
        out=analytic(*args)
        verify(out==independent(*args),("grid",args))
        translated=analytic(*map(Q,(g,h,a+11,b+11,p)))
        if g+h:
            _,base,step,x,f1,f2=out
            verify(f1+f2==p and translated==("resolved",base+11,step,x+11,f1,f2),("balance",args))
            verify(min(a,b)<=base<=max(a,b),("reference",args))
        else:
            verify(out==translated,("singular",args))
        count+=1
    print(f"anchors={len(anchors)} grid={count} hardware=not-run")
    print("same node=23 apportioned (21,2) versus (20,3)")
if __name__ == "__main__":
    main()
