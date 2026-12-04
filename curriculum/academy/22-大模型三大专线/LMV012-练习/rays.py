"""Ideal paper-camera model; exact rational arithmetic, no device I/O."""
from dataclasses import dataclass
from fractions import Fraction as F
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
@dataclass(frozen=True)
class Camera:
    fx: F
    fy: F
    cx: F
    cy: F
    def __post_init__(self):
        if self.fx<=0 or self.fy<=0: raise ValueError("positive focal lengths required")
    def ray(self,u,v):
        return ((F(u)-self.cx)/self.fx,(F(v)-self.cy)/self.fy,F(1))
    def project(self,xyz):
        x,y,z=map(F,xyz)
        if z<=0: raise ValueError("positive depth required")
        return (self.fx*x/z+self.cx,self.fy*y/z+self.cy)
    def crop_scale(self,x0,y0,sx,sy):
        sx,sy=F(sx),F(sy)
        if sx<=0 or sy<=0: raise ValueError("positive scales required")
        return Camera(sx*self.fx,sy*self.fy,sx*(self.cx-x0),sy*(self.cy-y0))
def report():
    d=json.loads((HERE/"fixture.json").read_text(encoding="utf-8"))
    cam=Camera(*map(F,d["camera"]))
    x,y=d["crop"]
    sx,sy=map(F,d["scale"])
    u,v=d["pixel"]
    q=sx*(u-x),sy*(v-y)
    new=cam.crop_scale(x,y,sx,sy)
    series=lambda t:list(map(str,t))
    return dict(pixel_new=series(q),intrinsics=series((new.fx,new.fy,new.cx,new.cy)),
                reference_ray=series(cam.ray(u,v)),matching_ray=series(new.ray(*q)),
                stale_ray=series(cam.ray(*q)))
if __name__=="__main__": print(json.dumps(report(),indent=2))
