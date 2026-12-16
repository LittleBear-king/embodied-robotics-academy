"""Only synthetic square poses and finite observation classes."""
from collections import Counter
from itertools import product
import json
import numpy as np

CORNERS = ((1,1),(-1,1),(-1,-1),(1,-1))
ORDER = ('shape','tag','pair','wrong')
MATS = (
    ((1,0),(0,1)), ((0,-1),(1,0)), ((-1,0),(0,-1)), ((0,1),(-1,0))
)

def move(pose,p):
    k, mirror, tx, ty = pose
    x,y=p
    if mirror: x=-x
    for _ in range(k): x,y=-y,x
    return x+tx,y+ty

def move_numpy(pose,p):
    k, mirror, tx, ty = pose
    r=np.array(MATS[k],dtype=int)
    m=np.diag([-1 if mirror else 1,1])
    return tuple((r@m@p+[tx,ty]).tolist())

def view(pose,mode,engine):
    corners=tuple(engine(pose,p) for p in CORNERS)
    shape=tuple(sorted(corners))
    if mode=='shape': return shape
    if mode=='tag': return shape,corners[0]
    if mode=='pair': return shape,corners[0],corners[1]
    return shape,corners[0],corners[2]

def check(ok,msg):
    if not ok: raise RuntimeError(msg)

def main():
    poses=list(product(range(4),range(2),range(-1,2),range(-1,2)))
    legal=[p for p in poses if all(abs(z)<=1 for q in CORNERS for z in move(p,q))]
    legal_np=[p for p in poses if all(abs(z)<=1 for q in CORNERS for z in move_numpy(p,q))]
    check(legal==legal_np,"exact and numerical legal-set equality")
    check(len(legal)==8 and all(p[2:]==(0,0) for p in legal),'paper enclosure')
    parts={}
    for mode in ORDER:
        a=Counter(view(p,mode,move) for p in legal)
        b=Counter(view(p,mode,move_numpy) for p in legal)
        check(a==b,'two engines')
        parts[mode]=sorted(a.values())
    check(parts=={'shape':[8],'tag':[2]*4,'pair':[1]*8,'wrong':[2]*4},'fiber sizes')
    check(view((0,0,0,0),'tag',move)==view((3,1,0,0),'tag',move),'residual symmetry')
    check(view((0,0,0,0),'pair',move)!=view((3,1,0,0),'pair',move),'second mark')
    check(not any(p[2:]!=(0,0) for p in legal),'translation closed')
    check(move((1,1,-1,1),(2,0))==move_numpy((1,1,-1,1),(2,0)),'off-corner witness')
    print(json.dumps({'candidate_poses':len(poses),'legal':len(legal),'fibers':parts,'controls':6},
                     sort_keys=True))

if __name__=='__main__':
    main()
