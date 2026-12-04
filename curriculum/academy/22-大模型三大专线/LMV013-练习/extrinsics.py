"""Exact synthetic frame math for already declared rigid transforms."""
from dataclasses import dataclass
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def mv(m,v): return tuple(dot(row,v) for row in m)
def trans(m): return tuple(zip(*m))
def vec(x):
    if len(x)!=3 or any(type(v) is not int for v in x): raise ValueError("expected integer triple")
    return tuple(x)
def add(a,b): return tuple(x+y for x,y in zip(a,b))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
@dataclass(frozen=True)
class Map:
    src: str
    dst: str
    r: tuple
    t: tuple
    def __post_init__(self):
        if not self.src or not self.dst or self.src==self.dst or len(self.r)!=3: raise ValueError("frame or matrix")
        a,b,c=map(vec,self.r)
        vec(self.t)
        if [dot(v,v) for v in (a,b,c)]!=[1,1,1] or cross(a,b)!=c:
            raise ValueError("need exact proper rotation")
    def point(self,frame,p):
        if frame!=self.src: raise ValueError("wrong source")
        return self.dst,add(mv(self.r,vec(p)),self.t)
    def direction(self,frame,d):
        if frame!=self.src: raise ValueError("wrong source")
        return self.dst,mv(self.r,vec(d))
    def inverse(self):
        r=trans(self.r)
        return Map(self.dst,self.src,r,tuple(-v for v in mv(r,self.t)))
def data():
    d=json.loads((HERE/"fixture.json").read_text(encoding="utf-8"))
    return Map(d["source"],d["destination"],tuple(map(tuple,d["rows"])),tuple(d["offset"])),d
def report():
    f,d=data()
    p=f.point(f.src,d["point"])
    back=f.inverse().point(*p)
    wrong=add(mv(f.inverse().r,p[1]),tuple(-x for x in f.t))
    return dict(point_camera=p,origin_in_camera=f.point(f.src,(0,0,0)),
                camera_center_world=f.inverse().point(f.dst,(0,0,0)),camera_direction=f.direction(f.src,d["direction"]),
                round_trip=list(back),round_trip_error=sub(back[1],d["point"]),wrong_inverse_error=sub(wrong,d["point"]))
if __name__=="__main__": print(json.dumps(report(),indent=2))
