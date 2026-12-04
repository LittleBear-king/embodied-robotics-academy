"""Synthetic points, exact ideal projection and cell-wise depth comparison."""
from fractions import Fraction as F
from pathlib import Path
import json
HERE=Path(__file__).resolve().parent
def audit(camera,points):
    frame={}; nearest={}
    for key,x,y,z in points:
        if key in frame: raise ValueError("duplicate key")
        X=x-camera; Z=z
        if Z<=0:
            frame[key]=(None,Z,'behind'); continue
        u,v=F(3*X,Z)+3,F(3*y,Z)+2
        if not (0<=u<7 and 0<=v<5):
            frame[key]=(None,Z,'outside');continue
        cell=(int(u),int(v)); frame[key]=(cell,Z,None)
        nearest[cell]=min(nearest.get(cell,Z),Z)
    return {k:dict(cell=cell,depth=z,status=status or ('visible' if nearest[cell]==z else 'occluded'))
            for k,(cell,z,status) in frame.items()}
def load(): return json.loads((HERE/'fixture.json').read_text(encoding='utf8'))
def report(): return {k:audit(c,load()) for k,c in (('A',0),('B',3))}
if __name__=='__main__':print(json.dumps(report(),indent=2))
