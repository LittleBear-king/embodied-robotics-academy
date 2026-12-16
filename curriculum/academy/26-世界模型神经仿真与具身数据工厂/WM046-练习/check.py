from fractions import Fraction as Q
from itertools import product
from math import floor,ceil

CELLS=((1,1),(2,1),(2,2),(3,2))
ROTS=((1,0,0,1),(0,-1,1,0),(-1,0,0,-1),(0,1,-1,0))
STEP=2
ORIGIN=(100,20)

def extent(points):
    x,y=zip(*points)
    return min(x),min(y),max(x),max(y)

def apply(p,r,t):
    a,b,c,d=r
    x,y=p
    return a*x+b*y+t[0],c*x+d*y+t[1]

def corner_route(cells,r,t):
    return extent(apply((STEP*(i+u),STEP*(j+v)),r,t)
                  for i,j in cells for u,v in product((0,1),repeat=2))

def center_route(cells,r,t):
    a,b,c,d=r
    hx=Q(STEP,2)*(abs(a)+abs(b))
    hy=Q(STEP,2)*(abs(c)+abs(d))
    centers=(apply((STEP*i+Q(STEP,2),STEP*j+Q(STEP,2)),r,t) for i,j in cells)
    x0,y0,x1,y1=extent(centers)
    return x0-hx,y0-hy,x1+hx,y1+hy

def need(ok,msg):
    if not ok:
        raise RuntimeError(msg)

base=corner_route(CELLS,ROTS[1],ORIGIN)
need(base==center_route(CELLS,ROTS[1],ORIGIN)==(94,22,98,28),'fixture')
need(corner_route(CELLS+((4,2),),ROTS[1],ORIGIN)[3]==30,'unknown counterworld')
wrong_centers=extent(apply((2*i+1,2*j+1),ROTS[1],ORIGIN) for i,j in CELLS)
need(wrong_centers==(95,23,97,27),'center-only negative control')
need(corner_route(CELLS,ROTS[3],ORIGIN)!=base,'axis sign control')
dx,dy=Q(5,8),Q(3,8)
padded=(base[0]-dx,base[1]-dy,base[2]+dx,base[3]+dy)
quant=floor(padded[0]),floor(padded[1]),ceil(padded[2]),ceil(padded[3])
need(quant==(93,21,99,29),'outward fixture')
need(tuple(map(round,padded))!=quant,'nearest is not containment')
need(floor(Q(-1,4))==-1 and ceil(Q(-1,4))==0,'negative coordinate')
tilt=(Q(3,5),Q(-4,5),Q(4,5),Q(3,5))
sparse=((0,0),(1,1))
true=corner_route(sparse,tilt,(0,0))
wide=extent(apply(p,tilt,(0,0)) for p in product((0,4),repeat=2))
need(true==center_route(sparse,tilt,(0,0)) and true!=wide,'bbox order strict')
n=0
grid=tuple(product(range(3),repeat=2))
for mask in range(1,1<<len(grid)):
    cells=tuple(v for i,v in enumerate(grid) if (mask>>i)&1)
    for r in ROTS:
        need(corner_route(cells,r,(-3,7))==center_route(cells,r,(-3,7)),'grid exact')
        n+=1
print('observed bbox / outward envelope:',base,quant)
print('center-only / unobserved possible cap:',wrong_centers,30)
print('two-route exact cases:',n)

need(true==(Q(-2),Q(0),Q(6,5),Q(28,5)), 'slanted cell extent')
need(wide==(Q(-16,5),Q(0),Q(12,5),Q(28,5)), 'slanted precoarse extent')
def anchored_out(a,b,origin,step):
    return origin+step*floor((a-origin)/step),origin+step*ceil((b-origin)/step)
need(anchored_out(padded[0],padded[2],Q(1,4),Q(1))==(Q(373,4),Q(397,4)),
     'offset lattice')
need(extent(apply((STEP*i,STEP*j),ROTS[1],ORIGIN) for i,j in CELLS)!=base,
     'grid index as center negative')
print('offset lattice / slanted bbox:',anchored_out(padded[0],padded[2],Q(1,4),Q(1)),true)
