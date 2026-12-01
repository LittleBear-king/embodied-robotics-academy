"""Optional MuJoCo no-GUI readback of a completely invented explicit inertia."""
from inertia_witness import calc
import mujoco
import numpy as np

# fullinertia order: xx yy zz xy xz yz, about COM, expressed in body axes.
xml='''<mujoco model="paper-link">
 <worldbody><body name="part"><freejoint/>
 <inertial pos="1 2 0" mass="12" fullinertia="32.8 27.2 52 -9.6 0 0"/>
 </body></worldbody>
</mujoco>'''
m=mujoco.MjModel.from_xml_string(xml)
rot=np.zeros(9,dtype=float)
mujoco.mju_quat2Mat(rot,m.body_iquat[1])
rot=rot.reshape(3,3)
w=rot@np.diag(m.body_inertia[1])@rot.T
ref=np.asarray(calc()[0],dtype=float)
assert np.allclose(w,ref,rtol=0,atol=1e-8)
assert np.array_equal(m.body_ipos[1],(1,2,0)) and m.body_mass[1]==12
print(mujoco.__version__,"readback eigenvalues",sorted(round(float(v),9) for v in m.body_inertia[1]))
print("Tensor reconstructed at center of mass; no step, viewer, geometry mass, or physical use.")
