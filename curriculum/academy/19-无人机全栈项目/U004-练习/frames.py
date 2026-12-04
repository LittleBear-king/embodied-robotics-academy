"""Synthetic indoor static frame tree, integer millimetres, no device access."""
from dataclasses import dataclass
from math import isfinite
import json

I = ((1,0,0),(0,1,0),(0,0,1))
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def valid_vec(v): return len(v)==3 and all(type(x) in (int,float) and isfinite(x) for x in v)

@dataclass(frozen=True)
class Pose:
    origin: tuple
    axes: tuple
    def __post_init__(self):
        if not valid_vec(self.origin) or len(self.axes)!=3 or not all(valid_vec(v) for v in self.axes):
            raise ValueError("invalid coordinates")
        a,b,c=self.axes
        if any(dot(v,v)!=1 for v in self.axes) or cross(a,b)!=c:
            raise ValueError("not the supported exact right-handed basis")
    def up(self,p):
        return tuple(self.origin[j]+sum(self.axes[i][j]*p[i] for i in range(3)) for j in range(3))
    def down(self,p):
        v=tuple(x-y for x,y in zip(p,self.origin))
        return tuple(dot(a,v) for a in self.axes)

class Tree:
    def __init__(self, edges):
        self.edges=dict(edges)
        if "room" in self.edges: raise ValueError("room has no parent")
        for node in self.edges: self.path(node)
    def path(self,node):
        seen=set()
        poses=[]
        while node!="room":
            if node in seen or node not in self.edges: raise ValueError("cycle or missing parent")
            seen.add(node)
            node,pose=self.edges[node]
            poses.append(pose)
        return poses
    def convert(self,p,src,dst):
        if not valid_vec(p): raise ValueError("invalid point")
        for pose in self.path(src): p=pose.up(p)
        for pose in reversed(self.path(dst)): p=pose.down(p)
        return p

def fixture():
    return Tree({"body":("room",Pose((600,800,500),((0,1,0),(-1,0,0),(0,0,1)))),
                 "camera":("body",Pose((100,30,20),((0,-1,0),(0,0,-1),(1,0,0)))),
                 "probe":("body",Pose((-50,40,90),I))})

if __name__=="__main__":
    t=fixture()
    print(json.dumps({"camera_origin_room":t.convert((0,0,0),"camera","room"),
                      "camera_point_room":t.convert((20,-10,300),"camera","room"),
                      "camera_point_probe":t.convert((20,-10,300),"camera","probe"),
                      "probe_origin_room":t.convert((0,0,0),"probe","room")},indent=2))
