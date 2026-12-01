"""Tiny optional MuJoCo witness, no viewer, contact response, device, or authentic asset."""
import mujoco
from proxy_audit import MANUAL,PARTS,PROBES

def geom(i,b,enabled=True):
    x0,x1,y0,y1=b
    role='' if enabled else 'contype="0" conaffinity="0"'
    return (f'<geom name="g{i}" type="box" size="{(x1-x0)/2} {(y1-y0)/2} 0.5" '
            f'pos="{(x0+x1)/2} {(y0+y1)/2} 0" {role}/>')

def read(boxes,xy,include_visual=False):
    x,y=xy
    geoms="".join(geom(i,b) for i,b in enumerate(boxes))
    if include_visual: geoms+=geom("visual",MANUAL,False)
    xml=f'''<mujoco model="fictional-bracket">
    <option gravity="0 0 0"/>
    <worldbody>{geoms}
      <body pos="{float(x)} {float(y)} 0">
        <freejoint/><geom name="probe" type="sphere" size="0.25" mass="1"/>
      </body>
    </worldbody></mujoco>'''
    model=mujoco.MjModel.from_xml_string(xml)
    data=mujoco.MjData(model)
    mujoco.mj_forward(model,data)
    return data.ncon>0

if __name__=="__main__":
    plain={name:read(PARTS,(x,y)) for name,x,y in PROBES}
    with_render={name:read(PARTS,(x,y),True) for name,x,y in PROBES}
    outer={name:read((MANUAL,),(x,y)) for name,x,y in PROBES}
    assert plain==with_render=={"gap":False,"arm":True,"outside":False,"near_inner_wall":True}
    assert outer=={"gap":True,"arm":True,"outside":False,"near_inner_wall":True}
    print(mujoco.__version__,plain,outer)
    print("Forward contact query only. No viewer, motion, or device validation.")
