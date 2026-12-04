"""Synthetic 3D base frame versus camera look-at; standard library only."""
from pathlib import Path
import json,math,sys

def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def unit(a): return tuple(x/math.sqrt(dot(a,a)) for x in a)
def clean(xs): return [0.0 if abs(x)<1e-11 else round(x,10) for x in xs]

def cases():
    a=dict(origin=[10,20,30],forward=[10,23,30],left=[6,21,30],up=[0,0,1],
           point=[8,25,34],look_at=[10,20,30],camera_offset=[0,-12,5],
           universe="paper-units/v1")
    def record(**kw): return {**a,**kw}
    return {
      "base":a,"view_only":record(look_at=[8,25,34]),
      "tilted_view":record(camera_offset=[12,0,3]),
      "translated":record(origin=[17,18,35],forward=[17,21,35],left=[13,19,35],
                           point=[15,23,39],look_at=[17,18,35]),
      "offset_plane":record(left=[6,26,30]),"swapped":record(forward=a["left"],left=a["forward"]),
      "same":record(forward=a["origin"]),"collinear":record(left=[10,26,30]),
      "near_collinear":record(left=[9,120,30]),"missing_up":record(up=None),
      "bad_namespace":record(universe="other"),"no_camera":record(look_at=None),
      "collapsed_camera":record(camera_offset=[0,0,0]),
      "rotated":record(origin=[-20,10,30],forward=[-23,10,30],left=[-21,6,30],
                       point=[-25,8,34],look_at=[-20,10,30],camera_offset=[12,0,5]),
    }

def derive(c):
    def reject(why): return dict(status="unknown",reason=why,base=None,local=None,view=None)
    if c["universe"]!="paper-units/v1":return reject("namespace")
    if c["up"] is None:return reject("up-witness")
    o=c["origin"]
    u,v=sub(c["forward"],o),sub(c["left"],o)
    n=cross(u,v)
    uu,vv,nn=dot(u,u),dot(v,v),dot(n,n)
    if min(uu,vv)==0:return reject("coincident")
    if nn==0 or 100*nn<uu*vv:return reject("plane-condition")
    if dot(n,c["up"])<=0:return reject("orientation")
    x,z=unit(u),unit(n)
    y=cross(z,x)
    axes=(x,y,z)
    d=sub(c["point"],o)
    view=None
    if c["look_at"] is not None and dot(c["camera_offset"],c["camera_offset"])>0:
        look=c["look_at"]; off=c["camera_offset"]
        view=dict(look_at=look,eye=[a+b for a,b in zip(look,off)],distance_squared=dot(off,off))
    return dict(status="base-ready",reason=None,base=dict(origin=o,axes=[clean(w) for w in axes]),
                local=clean(dot(w,d) for w in axes),view=view)

def main():
    r=cases()
    t=json.dumps(dict(raw=r,result={k:derive(v) for k,v in r.items()}),sort_keys=True,indent=2)+"\n"
    if len(sys.argv)==1: print(t,end="")
    elif len(sys.argv)==3 and sys.argv[1]=="--new-dir":
        p=Path(sys.argv[2]);p.mkdir();(p/"report.json").write_text(t,encoding="utf8")
    else: raise SystemExit("usage: lab.py [--new-dir NEW_PATH]")
if __name__=="__main__":main()
