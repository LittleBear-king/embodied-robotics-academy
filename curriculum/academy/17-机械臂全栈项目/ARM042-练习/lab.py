from argparse import ArgumentParser
from itertools import product
from pathlib import Path
import json

A=((1,1,1),(2,0,0),(1,0,0),1)
B=((-1,1,-1),(-2,0,0),(1,0,0),1)
CLOCK=((1,0),(0,1),(-1,0),(0,-1))

def sample(spec,q):
    diag,origin,mark,sense=spec
    x,y,z=mark
    c,s=CLOCK[(q*sense)%4]
    point=(c*x-s*y,s*x+c*y,z)
    return [a+r*v for a,r,v in zip(origin,diag,point)]

def trace(left,right):
    poses=[(0,0),(1,0),(-1,0),(0,1),(0,-1),(1,1),(2,2)]
    return {f'{a},{b}':[sample(left,a),sample(right,b)] for a,b in poses}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    cases={'reference':trace(A,B),
           'right_world_axis_misread':trace(A,(*B[:3],-1)),
           'axial_witness':trace((*A[:2],(0,0,1),1),(*B[:2],(0,0,1),1)),
           'right_origin_shift':trace(A,(B[0],(-2,1,0),B[2],1)),
           'both_signs_reverse':trace((*A[:3],-1),(*B[:3],-1))}
    grid={f'{m},{n},{s},{q}':sample((B[0],B[1],(m,n,1),s),q)
          for m,n,s,q in product((-1,0,1),(-1,0,1),(-1,1),(-1,0,1,2))}
    (d/'report.json').write_text(json.dumps({'scope':'paper-only','cards':cases,'grid':grid},
                         sort_keys=True,indent=2)+'\n',encoding='utf-8')
