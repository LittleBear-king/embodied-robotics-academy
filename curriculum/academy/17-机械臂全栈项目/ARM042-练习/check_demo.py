from itertools import product
from pathlib import Path
import json,sys

def need(yes):
    if not yes:
        raise ValueError('independent mirrored-frame check failed')

steps=[(0,0),(1,0),(-1,0),(0,1),(0,-1),(1,1),(2,2)]
L={0:[3,0,0],1:[2,1,0],-1:[2,-1,0],2:[1,0,0]}
R={0:[-3,0,0],1:[-2,1,0],-1:[-2,-1,0],2:[-1,0,0]}
def reverse(q):
    return 2 if q==2 else -q
cards={
 'reference':{f'{a},{b}':[L[a],R[b]] for a,b in steps},
 'right_world_axis_misread':{f'{a},{b}':[L[a],R[reverse(b)]] for a,b in steps},
 'axial_witness':{f'{a},{b}':[[2,0,1],[-2,0,-1]] for a,b in steps},
 'right_origin_shift':{f'{a},{b}':[L[a],[R[b][0],R[b][1]+1,0]] for a,b in steps},
 'both_signs_reverse':{f'{a},{b}':[L[reverse(a)],R[reverse(b)]] for a,b in steps},
}
def world(x,y,k):
    return {0:[-2-x,y,-1],1:[-2+y,x,-1],-1:[-2-y,-x,-1],2:[-2+x,-y,-1]}[k]

o=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
need(set(o)=={'scope','cards','grid'} and o['scope']=='paper-only')
need(o['cards']==cards)
g={f'{m},{n},{s},{q}':world(m,n,2 if q==2 else s*q)
   for m,n,s,q in product((-1,0,1),(-1,0,1),(-1,1),(-1,0,1,2))}
need(o['grid']==g)
print('5 trace families / 35 pose cards and 72 independent world-coordinate cases passed')
