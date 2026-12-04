"""BF101: deterministic synthetic observations; no camera, middleware or actuator."""
from dataclasses import dataclass, replace
import json
import math


@dataclass(frozen=True)
class Camera:
    w: int = 640
    h: int = 480
    fx: float = 500
    fy: float = 500
    cx: float = 320
    cy: float = 240
    frame: str = "head_camera_optical"
    revision: str = "camA-r1"


@dataclass(frozen=True)
class Packet:
    uv: tuple | None
    sampled_ms: int = 1000
    received_ms: int = 1010
    clock: str = "replay_A"
    frame: str = "head_camera_optical"
    revision: str = "camA-r1"


def project(xyz, c):
    x, y, z = xyz
    if not all(math.isfinite(v) for v in xyz) or z <= 0:
        raise ValueError("point behind camera or invalid")
    return c.cx + c.fx*x/z, c.cy + c.fy*y/z


def observe(p, c, now_ms, *, max_age_ms=80, clock="replay_A"):
    """Synthetic policy only: no extrapolation. Never emits motor commands."""
    def result(reason, ray=None):
        return {"status": reason, "frame": c.frame, "ray": ray,
                "sampled_ms": p.sampled_ms}
    if clock != p.clock:
        return result("unmatched_clock")
    if p.frame != c.frame or p.revision != c.revision:
        return result("bad_metadata")
    if not all(math.isfinite(v) for v in (c.fx,c.fy,c.cx,c.cy)) or min(c.fx,c.fy,c.w,c.h)<=0:
        return result("bad_calibration")
    if not p.sampled_ms <= p.received_ms <= now_ms:
        return result("invalid_time")
    if now_ms - p.sampled_ms > max_age_ms:
        return result("stale")
    if p.uv is None:
        return result("no_detection")
    u,v=p.uv
    if not (0 <= u < c.w and 0 <= v < c.h):
        return result("unusable_pixel")
    x,y=(u-c.cx)/c.fx,(v-c.cy)/c.fy
    n=math.hypot(x,y,1.)
    return result("ok", (x/n,y/n,1/n))


def yawrotate(a, v):
    x,y,z=v
    cs,sn=math.cos(a),math.sin(a)
    return cs*x-sn*y,sn*x+cs*y,z


def bearing_in_base(ray, head_yaw_deg):
    # Optical frame (right,down,forward) -> level body (forward,left,up).
    r,d,f=ray
    return yawrotate(math.radians(head_yaw_deg),(f,-r,-d))


def gate_case():
    c=Camera()
    base=Packet((420,240))
    cases=[
        ("right",base),("hidden",replace(base,uv=None)),
        ("cached",replace(base,sampled_ms=900)),("mirrored_metadata",replace(base,frame="ui_mirrored")),
        ("new_zoom",replace(base,revision="camA-r2")),
        ("outside",replace(base,uv=(640,240))),
        ("clock_reset",replace(base,clock="replay_B"))]
    return {k:observe(p,c,1020)["status"] for k,p in cases}


def demo():
    c=Camera()
    rows=[]
    for yaw in (-30,30):
        # Origin fixed at nose; one asymmetric off-origin landmark, both synthetic.
        a=math.radians(yaw)
        nose=(0.,0.,1.)
        x0,y0,z0=.06,.02,.025
        neighbor=(math.cos(a)*x0+math.sin(a)*z0,y0,
                  1-math.sin(a)*x0+math.cos(a)*z0)
        rows.append({"template_yaw_deg":yaw, "nose_px":project(nose,c),
                     "neighbor_px":tuple(round(x,4) for x in project(neighbor,c))})
    obs=observe(Packet((420,240)),c,1020)
    def azimuth(yaw):
        x,y,_=bearing_in_base(obs["ray"],yaw)
        return round(math.degrees(math.atan2(y,x)),4)
    return {"synthetic":True,"same_nose":rows,"gate":gate_case(),
            "base_bearing_deg":{"level":azimuth(0),"head_left_20":azimuth(20)},
            "range_is_unobservable":project((.2,0,1),c)==project((.4,0,2),c),
            "no_actuation":True}

if __name__=="__main__":
    print(json.dumps(demo(),ensure_ascii=False,indent=2))
