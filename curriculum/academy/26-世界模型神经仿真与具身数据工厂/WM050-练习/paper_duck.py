from fractions import Fraction
from itertools import product

SRC = ((1,1),(3,1),(1,4),(2,2))
BASES = tuple((a,0,0,b) if mode==0 else (0,a,b,0)
              for mode,a,b in product((0,1),(-1,1),(-1,1)))
MATS = tuple(tuple(s*x for x in b) for s,b in product((1,2),BASES))

def map_point(params, p):
    a,b,c,d,tx,ty = params
    x,y = p
    return (a*x+b*y+tx,c*x+d*y+ty)

def get_linear(src,tgt):
    (x0,y0),(x1,y1),(x2,y2)=src[:3]
    dx,dy=x1-x0,y1-y0
    ex,ey=x2-x0,y2-y0
    det=dx*ey-dy*ex
    if not det:
        return None
    def solve(v0,v1,v2):
        u,v=v1-v0,v2-v0
        a,b=Fraction(u*ey-dy*v,det),Fraction(dx*v-u*ex,det)
        return a,b,v0-a*x0-b*y0
    (a,b,tx),(c,d,ty)=tuple(solve(*(p[i] for p in tgt[:3])) for i in (0,1))
    result=(a,b,c,d,tx,ty)
    if result[:4] not in MATS or any(map_point(result,p)!=q for p,q in zip(src,tgt)):
        return None
    return result

def seek(src,tgt):
    solutions=[]
    for a,b,c,d in MATS:
        x,y=src[0]
        u,v=tgt[0]
        candidate=(a,b,c,d,u-a*x-b*y,v-c*x-d*y)
        if tuple(map_point(candidate,p) for p in src)==tgt:
            solutions.append(candidate)
    return solutions[0] if len(solutions)==1 else None

def parity(param):
    a,b,c,d,*_=param
    return "reflected" if a*d-b*c<0 else "proper"

def main():
    cases=0
    for mat,t in product(MATS,product(range(-2,3),repeat=2)):
        exact=mat+t
        tgt=tuple(map_point(exact,p) for p in SRC)
        for e in product((-1,0,1),repeat=2):
            varying=tgt[:3]+((tgt[3][0]+e[0],tgt[3][1]+e[1]),)
            expected=exact if e==(0,0) else None
            if get_linear(SRC,varying)!=expected or seek(SRC,varying)!=expected:
                raise RuntimeError("anchor disagreement")
            cases+=1
    ref=(-1,0,0,1,0,0)
    proper=(0,-1,1,0,2,1)
    for case,wanted in ((ref,"reflected"),(proper,"proper")):
        tgt=tuple(map_point(case,p) for p in SRC)
        if parity(seek(SRC,tgt))!=wanted:
            raise RuntimeError("wrong parity")
    unknown=(3,0,0,3,0,0)
    tgt=tuple(map_point(unknown,p) for p in SRC)
    if seek(SRC,tgt) is not None or get_linear(SRC,tgt) is not None:
        raise RuntimeError("scale contract was bypassed")
    once=tuple(map_point((1,0,0,1,1,0),p) for p in SRC)
    twice=tuple(map_point((1,0,0,1,1,0),p) for p in once)
    if seek(SRC,once)==seek(SRC,twice):
        raise RuntimeError("double transform hidden")
    col=((0,0),(1,0),(2,0),(3,0))
    if get_linear(col,col) is not None or seek(col,col) is not None:
        raise RuntimeError("collinear ambiguity ignored")
    print(f"replays={cases} named=5")

if __name__ == "__main__":
    main()
