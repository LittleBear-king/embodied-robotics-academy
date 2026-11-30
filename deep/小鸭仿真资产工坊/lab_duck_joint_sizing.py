#!/usr/bin/env python3
"""Read-only, quasi-static motor-sizing screen for XgoDuck scene_walk.
This is a prescribed force sensitivity study, NOT a contact solve, dynamic
torque envelope, physical measurement, or permission to run hardware.
"""
import argparse
import hashlib
from pathlib import Path
import mujoco
import numpy as np

DEFAULT = Path("~/work/duck/xgoduck_rl/src/mjlab_microduck/robot/xgoduck/scene_walk.xml").expanduser()
LEGS = ("hip_yaw","hip_roll","hip_pitch","knee","ankle")
CASES = (
    ("stand_equal", "STAND", .5, .5),
    ("stand_left_prescribed", "STAND", 1., 0.),
    ("sit_equal", "SIT", .5, .5),
)

def gather(m, pose, left, right):
    d = mujoco.MjData(m)
    mujoco.mj_resetDataKeyframe(m, d, m.key(pose).id)
    d.qvel[:] = 0
    mujoco.mj_forward(m, d)
    mass = float(mujoco.mj_getTotalmass(m))
    applied = np.zeros(m.nv)
    for side, share in (("left", left), ("right", right)):
        jv, jr = np.zeros((3,m.nv)), np.zeros((3,m.nv))
        name = side+"_foot"
        mujoco.mj_jacSite(m,d,jv,jr,m.site(name).id)
        f = np.array([0.,0.,mass*(-m.opt.gravity[2])*share])
        applied += jv.T@f
        for base in LEGS:
            j=m.joint(side+"_"+base)
            i=int(j.dofadr[0])
            v=d.site(name).xpos-d.xanchor[j.id]
            via_axis=np.dot(d.xaxis[j.id],np.cross(v,f))
            np.testing.assert_allclose((jv.T@f)[i],via_axis,atol=1e-10)
    residual=d.qfrc_bias.copy()-applied
    np.testing.assert_allclose(residual[:3],0,atol=1e-10)
    return residual

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scene",type=Path,default=DEFAULT)
    args=p.parse_args()
    scene=args.scene.resolve(strict=True)
    model=scene.with_name("robot_walk.xml")
    m=mujoco.MjModel.from_xml_path(str(scene))
    assert m.njnt==15 and m.nv==20
    np.testing.assert_allclose(m.opt.gravity[:2],[0,0],atol=1e-12)
    assert m.opt.gravity[2]<0
    for f in (scene, model):
        print(f.name,hashlib.sha256(f.read_bytes()).hexdigest())
    print(f"MuJoCo {mujoco.__version__}; model-only mass {mujoco.mj_getTotalmass(m):.6f} kg")
    print("case,base_moment_residual_Nm,left_hip_yaw,left_hip_roll,left_hip_pitch,left_knee,left_ankle")
    for tag,pose,l,r in CASES:
        assert 0<=l<=1 and 0<=r<=1 and abs(l+r-1)<1e-12
        res=gather(m,pose,l,r)
        idx=[int(m.joint("left_"+x).dofadr[0]) for x in LEGS]
        values=[np.linalg.norm(res[3:6]),*res[idx]]
        print(tag+","+",".join(f"{x:+.5f}" for x in values))
        assert np.all(np.isfinite(values))
    print("PASS Jacobian torque agrees with projected r×F for both legs.")
    print("Nonzero floating-base moment means the imposed load is not a static balance solution.")

if __name__ == "__main__":
    main()
