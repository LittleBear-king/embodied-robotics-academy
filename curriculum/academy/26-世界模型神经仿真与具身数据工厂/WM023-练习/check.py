"""WM023 fictional reading-page rectangles and annotation validity only."""
from fractions import Fraction as Q
from itertools import product

def clip(box,crop):
    x,y,r,b=box
    X,Y,R,B=crop
    u,v,w,z=max(x,X),max(y,Y),min(r,R),min(b,B)
    if u>=w or v>=z:
        return None
    return u,v,w,z

def transform(box,crop,width,height,sighted=True):
    if not sighted:
        return "unknown",None
    active=clip(box,crop)
    if active is None:
        return "outside",None
    x,y,r,b=active
    X,Y,R,B=crop
    a,b_scale=Q(width,R-X),Q(height,B-Y)
    mapped=((x-X)*a,(y-Y)*b_scale,(r-X)*a,(b-Y)*b_scale)
    return ("full" if active==box else "partial"),mapped

def scan(box,crop,width,height,sighted=True):
    if not sighted:
        return "unknown",None
    x,y,r,b=box
    X,Y,R,B=crop
    xs=[i for i in range(x,r) if X<=i<R]
    ys=[i for i in range(y,b) if Y<=i<B]
    if not xs or not ys:
        return "outside",None
    state="full" if len(xs)==r-x and len(ys)==b-y else "partial"
    return state, (Q((xs[0]-X)*width,R-X),Q((ys[0]-Y)*height,B-Y),
                  Q((xs[-1]+1-X)*width,R-X),Q((ys[-1]+1-Y)*height,B-Y))

def require(x):
    if not x:
        raise RuntimeError("WM023 check failed")

def main():
    rects=[(x,y,r,b) for x,y,r,b in product(range(4),repeat=4) if x<r and y<b]
    n=0
    for a,c,w,h,p in product(rects,rects,(1,3),(2,4),(False,True)):
        require(transform(a,c,w,h,p)==scan(a,c,w,h,p))
        n+=1
    fixture=((0,0,2,2),(1,0,4,2),5,2)
    require(transform(*fixture)==("partial",(0,0,Q(5,3),2)))
    require(transform(*fixture,False)==("unknown",None))
    require(transform((0,0,1,1),(1,0,3,2),2,2)==("outside",None))
    require(transform((2,2,3,3),(0,0,3,3),3,3)==("full",(2,2,3,3)))
    print("analytic / independent cell scan:",n)
    print("partial clip, missing-vs-outside, touching edge and full: passed")

if __name__=="__main__":
    main()
