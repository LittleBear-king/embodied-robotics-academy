"""Synthetic paper symbols only; no actuator, model, file, or network."""
from fractions import Fraction as Q
from itertools import product

TARGET=(0,0,4,4)
GRID=range(5)

def must(ok, thing):
    if not ok:
        raise RuntimeError(thing)

def convolve(xs,w):
    return tuple(Q(sum(xs[j] for j in range(max(0,i-w+1),i+1)),w)
                 for i in range(len(xs)))

def rolling(xs,w):
    total=0
    out=[]
    for i,x in enumerate(xs):
        total+=x
        if i>=w:
            total-=xs[i-w]
        out.append(Q(total,w))
    return tuple(out)

def scores(xs):
    e=sum((a-b)**2 for a,b in zip(xs,TARGET))
    r=sum((xs[i]-xs[i-1])**2 for i in range(1,len(xs)))
    return e,r

def brute(xs):
    pairs={scores(x) for x in xs}
    return sorted((a,b) for a,b in pairs
                  if not any(x<=a and y<=b and (x,y)!=(a,b)
                             for x,y in pairs))

def scan(xs):
    rows=sorted(set(map(scores,xs)))
    out=[]
    best=None
    for e,r in rows:
        if best is None or r<best:
            out.append((e,r))
            best=r
    return out

def main():
    n=0
    for length in range(1,7):
        for xs in product((-1,0,1),repeat=length):
            for w in range(1,5):
                must(convolve(xs,w)==rolling(xs,w),(xs,w))
                n+=1
    must(n==4368,n)
    x=(0,0,4,4,4)
    y=convolve(x,3)
    must(y==(0,0,Q(4,3),Q(8,3),4),'step')
    must(next(i for i,v in enumerate(y) if v>=3)==4,'threshold')
    for cutoff in range(5):
        points=[x for x in product(GRID,repeat=4) if x[2]>=cutoff]
        must(scan(points)==brute(points),cutoff)
    points=[x for x in product(GRID,repeat=4) if x[2]>=3]
    want=[(0,16),(1,10),(2,6),(3,5),(4,4),(6,3),(7,2),(10,1),(20,0)]
    must(len(points)==250 and scan(points)==want,'frontier')
    must(scores((0,0,2,4))==(4,8) and (0,0,2,4) not in points,
         'a lower variation is not feasibility')
    print('causal w=3 step: 0,0,4/3,8/3,4; crossing 3 slips by two slots')
    print('250 feasible sequences, frontier='+','.join(f'{e}:{r}' for e,r in want))
    print('rolling/convolution comparisons=4368; independent frontier cutoff checks=5')

if __name__=='__main__':
    main()
