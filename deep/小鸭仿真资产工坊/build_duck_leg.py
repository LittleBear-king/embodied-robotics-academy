#!/usr/bin/env python3
"""Generate two teaching assets from a deliberately small CAD handoff table.
Do not use this as a FreeCAD importer, general exporter or real servo calibration.
"""
import argparse
import json
import math
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET

P = Path(__file__).resolve().parent

def v(values):
    return " ".join(f"{x:.12g}" for x in values)

def vec_mm(values):
    return [x / 1000 for x in values]

def xyz_link(obj):
    return vec_mm(obj["com_mm"])

def box_inertia(link):
    x, y, z = vec_mm(link["box_mm"])
    m = link["mass_g"] / 1000
    assert min(m, x, y, z) > 0
    return [m*(y*y+z*z)/12, m*(x*x+z*z)/12, m*(x*x+y*y)/12]

def add(parent, tag, **kw):
    return ET.SubElement(parent, tag, kw)

def origin(parent, p):
    return add(parent, "origin", xyz=v(p), rpy="0 0 0")

def rad_bounds(joint):
    lo, hi = map(math.radians, joint["limits_deg"])
    assert lo < 0 < hi
    assert abs(sum(x*x for x in joint["axis"]) - 1) < 1e-10
    return lo, hi

def mk_urdf(links, joints):
    robot = ET.Element("robot",name="duck_leg_demo")
    for src in links:
        link = add(robot,"link",name=src["name"])
        inertial=add(link,"inertial")
        origin(inertial,xyz_link(src))
        add(inertial,"mass",value=v([src["mass_g"]/1000]))
        x,y,z=box_inertia(src)
        add(inertial,"inertia",ixx=v([x]),iyy=v([y]),izz=v([z]),ixy="0",ixz="0",iyz="0")
        for kind in ("visual","collision"):
            item=add(link,kind)
            origin(item,xyz_link(src))
            add(add(item,"geometry"),"box",size=v(vec_mm(src["box_mm"])))
    for j in joints:
        x=add(robot,"joint",name=j["name"],type="revolute")
        add(x,"parent",link=j["parent"])
        add(x,"child",link=j["child"])
        origin(x,vec_mm(j["origin_mm"]))
        add(x,"axis",xyz=v(j["axis"]))
        lo,hi=rad_bounds(j)
        add(x,"limit",lower=v([lo]),upper=v([hi]),effort="1",velocity="2")
    return robot

def mk_mjcf(links,joints,foot):
    doc=ET.Element("mujoco",model="duck_leg_demo")
    add(doc,"compiler",angle="radian",inertiafromgeom="false")
    add(doc,"option",timestep="0.001",gravity="0 0 -9.81")
    world=add(doc,"worldbody")
    add(world,"geom",name="ground",type="plane",pos="0 0 -0.235",size="0 0 0.05")
    bodies={}
    by_child={j["child"]:j for j in joints}
    for src in links: # handoff fixture requires parent before child, aligned local frames
        j=by_child.get(src["name"])
        parent=bodies[j["parent"]] if j else world
        b=add(parent,"body",name=src["name"],pos=v(vec_mm(j["origin_mm"])) if j else "0 0 0")
        bodies[src["name"]]=b
        if j:
            add(b,"joint",name=j["name"],type="hinge",axis=v(j["axis"]),limited="true",
                range=v(rad_bounds(j)),damping="0.02")
        com=v(xyz_link(src)); size=v([x/2 for x in vec_mm(src["box_mm"])])
        add(b,"inertial",pos=com,mass=v([src["mass_g"]/1000]),diaginertia=v(box_inertia(src)))
        add(b,"geom",name=src["name"]+"_collision",type="box",pos=com,size=size,group="0")
        add(b,"geom",name=src["name"]+"_visual",type="box",pos=com,size=size,
            contype="0",conaffinity="0",group="2")
    add(bodies[foot["link"]],"site",name="foot_probe",pos=v(vec_mm(foot["local_mm"])),size="0.005")
    acts=add(doc,"actuator")
    for j in joints:
        add(acts,"position",name=j["name"]+"_servo",joint=j["name"],kp="4",
            ctrllimited="true",ctrlrange=v(rad_bounds(j)),forcelimited="true",forcerange="-1 1")
    return doc

def q_from_motor_deg(raw, calibration):
    return calibration["direction"]*calibration["mechanical_rad_per_raw_rad"]*math.radians(
        raw-calibration["zero_raw_deg"])

def write_assets(out, src):
    if src["kind"] != "SYNTHETIC_ALIGNED_FRAMES_ONLY":
        raise ValueError("this teaching generator accepts synthetic aligned frames only")
    assert [x["name"] for x in src["links"]]==["base_link","thigh","shank"]
    assert [x["name"] for x in src["joints"]]==["hip_pitch","knee_pitch"]
    args=(src["links"],src["joints"])
    for name,xml in (("duck_leg.urdf",mk_urdf(*args)),("duck_leg.xml",mk_mjcf(*args,src["foot"]))):
        ET.indent(xml)
        with (out/name).open("xb") as f:
            ET.ElementTree(xml).write(f,encoding="utf-8",xml_declaration=True)

def verify(src):
    import mujoco
    import numpy as np
    from numpy.testing import assert_allclose
    with tempfile.TemporaryDirectory(prefix="duck-sim-assets-") as tmp:
        out=Path(tmp)
        write_assets(out, src)
        m=mujoco.MjModel.from_xml_path(str(out/"duck_leg.xml"))
        u=mujoco.MjModel.from_xml_path(str(out/"duck_leg.urdf"))
        assert (m.nq,m.nv,m.nu,u.nq,u.nv)==(2,2,2,2,2)
        for j in src["joints"]:
            assert_allclose(m.joint(j["name"]).range,rad_bounds(j),atol=1e-11)
            assert_allclose(u.joint(j["name"]).range,rad_bounds(j),atol=1e-11)
        print("PASS MJCF/URDF compile, degrees of freedom and limits; MuJoCo",mujoco.__version__)
        d=mujoco.MjData(m); e=mujoco.MjData(u)
        foot_local=np.array(vec_mm(src["foot"]["local_mm"]))
        l1=-src["joints"][1]["origin_mm"][2]/1000
        l2=-foot_local[2]
        for a,b in ((0,0),(0.30,0),(-0.30,0.20),(0,-0.41)):
            d.qpos[:]=[a,b]; e.qpos[:]=[a,b]
            mujoco.mj_forward(m,d); mujoco.mj_forward(u,e)
            exp=(-l1*math.sin(a)-l2*math.sin(a+b),0,-l1*math.cos(a)-l2*math.cos(a+b))
            assert_allclose(d.site("foot_probe").xpos,exp,atol=1e-10)
            tib=e.body("shank")
            assert_allclose(tib.xpos+tib.xmat.reshape(3,3)@foot_local,exp,atol=1e-10)
        print("PASS four poses: both formats agree with hand-computed foot XYZ")
        for link in src["links"][1:]:
            b=m.body(link["name"])
            assert_allclose(b.mass,[link["mass_g"]/1000],atol=1e-12)
            assert_allclose(sorted(b.inertia), sorted(box_inertia(link)),atol=1e-12)
        print("PASS rotating link mass, inertia and millimeter-to-meter conversion")
        for link in src["links"]:
            g=m.geom(link["name"]+"_visual")
            assert (g.contype.item(),g.conaffinity.item())==(0,0)
        print("PASS visual geoms disabled for contact")
        c=src["motor_mapping"]
        assert_allclose([q_from_motor_deg(x,c) for x in (120,130,110)],
                        [0,math.radians(-10),math.radians(10)],atol=1e-12)
        print("PASS synthetic motor zero and inverse direction")
        d.qpos[:]=0; d.qvel[:]=0; d.ctrl[:]=0; mujoco.mj_forward(m,d)
        assert d.ncon==0
        # Independent positive contact control: move the floor, not the robot.
        m.geom("ground").pos[2] = -0.195
        mujoco.mj_forward(m,d)
        pairs = [{m.geom(int(c.geom1)).name, m.geom(int(c.geom2)).name} for c in d.contact]
        assert {"ground","shank_collision"} in pairs
        assert all(not name.endswith("_visual") for pair in pairs for name in pair)
        print("PASS ground contact works when deliberately raised; no visual contact")
        bad=dict(src); bad["kind"]="UNVERIFIED_REAL_MODEL"
        try:
            write_assets(out, bad)
        except ValueError:
            print("PASS neutral clear of contacts; refuse unverified-real manifest")
        else:
            raise AssertionError("unexpected manifest acceptance")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--verify",action="store_true")
    g.add_argument("--out", type=Path, help="output path for new files; existing files are not overwritten")
    args=p.parse_args()
    with (P/"cad_handoff_synthetic.json").open() as f:
        src=json.load(f)
    if args.verify:
        verify(src)
    else:
        args.out.mkdir(exist_ok=True,parents=True)
        if any((args.out/x).exists() for x in ("duck_leg.xml","duck_leg.urdf")):
            p.error("choose an output directory without these files")
        write_assets(args.out,src)
        print("Wrote duck_leg.urdf and duck_leg.xml")

if __name__=="__main__":
    main()
