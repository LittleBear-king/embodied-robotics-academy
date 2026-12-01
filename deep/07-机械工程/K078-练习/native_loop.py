"""Optional inert native loop witness. Forward only, no real asset or device."""
from pathlib import Path
import math
import xml.etree.ElementTree as ET
import mujoco
from fourbar_math import A,residual

source=Path(__file__).with_name("paper_fourbar.xml").read_text()
root=ET.fromstring(source)
root.remove(root.find("equality"))
closed=mujoco.MjModel.from_xml_string(source)
opened=mujoco.MjModel.from_xml_string(ET.tostring(root,encoding="unicode"))
assert closed.nv==opened.nv==3 and closed.nu==opened.nu==0
assert closed.neq==1 and opened.neq==0

def sample(m,a,b,g):
    d=mujoco.MjData(m)
    d.qpos[:]=(a,g-a,b)
    mujoco.mj_forward(m,d)
    p=d.site("cut_from_left").xpos
    q=d.site("cut_from_right").xpos
    gap=math.dist(p,q)
    eq=int(sum(d.efc_type[:d.nefc]==int(mujoco.mjtConstraint.mjCNSTR_EQUALITY)))
    return gap,eq

for a,b,g in ((A,A,0),(A,A+0.1,0)):
    expected=math.hypot(*residual(a,b,g))
    close,rows=sample(closed,a,b,g)
    opened_gap,open_rows=sample(opened,a,b,g)
    assert abs(close-expected)<1e-10 and abs(opened_gap-expected)<1e-10
    assert rows==3 and open_rows==0
    print("mismatch",round(expected,12),"closure scalar rows",rows,open_rows)
print(mujoco.__version__,"forward only: equality rows do not project invented qpos onto the manifold.")

urdf_path=Path(__file__).with_name("paper_open_tree.urdf")
um=mujoco.MjModel.from_xml_path(str(urdf_path))
assert um.nv==3 and um.neq==0 and um.nu==0
for a,b,g in ((A,A,0),(A,A+0.1,0)):
    ud=mujoco.MjData(um)
    for name,value in (("left_angle",a),("bridge_relative",g-a),("right_angle",b)):
        ud.qpos[int(um.joint(name).qposadr[0])]=value
    mujoco.mj_forward(um,ud)
    def end(name,l):
        body=ud.body(name)
        return body.xpos+body.xmat.reshape(3,3)[:,0]*l
    assert abs(math.dist(end("bridge",4),end("right",2))-math.hypot(*residual(a,b,g)))<1e-10
print("optional URDF import: open tree matches both cut distances, zero equality rows")
