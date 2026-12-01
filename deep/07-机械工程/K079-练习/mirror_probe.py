"""No-GUI forward pose readback on a made-up mirrorable two-link model."""
import math
import mujoco
from six_points import SAMPLES,project,marker

m=mujoco.MjModel.from_xml_string('''<mujoco model="paper-mirror">
  <option gravity="0 0 0"/>
  <worldbody>
    <body name="left" pos="-2 0 0">
      <joint name="left_q" type="hinge" axis="0 0 1"/>
      <inertial pos="0 0 0" mass="1" diaginertia="1 1 1"/>
      <site name="left_dot" pos="1 0 0" size="0.01"/>
    </body>
    <body name="right" pos="2 0 0">
      <joint name="right_q" type="hinge" axis="0 0 1"/>
      <inertial pos="0 0 0" mass="1" diaginertia="1 1 1"/>
      <site name="right_dot" pos="-1 0 0" size="0.01"/>
    </body>
  </worldbody>
</mujoco>''')
assert m.nu==0
for row,raw,want in SAMPLES:
    d=mujoco.MjData(m)
    q=project(row,raw,(row.side,row.model))
    assert q==want
    d.qpos[int(m.joint(row.side+"_q").qposadr[0])]=float(q)
    mujoco.mj_forward(m,d)
    v=d.site(row.side+"_dot").xpos-d.body(row.side).xpos
    assert math.dist(tuple(v),(*marker(row.side,want),0.0))<1e-12
    print(row.side,raw,tuple(round(float(t),6) for t in v))
print(mujoco.__version__,"six forward position witnesses only; no actuator, steps, viewer or device.")
