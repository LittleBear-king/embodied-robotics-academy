"""Independent teaching witness: torques and absolute power balance by hand."""
import json
import sys
from pathlib import Path

p=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
def yes(delta,t,a,b,s,d):
    return dict(reason="eligible",x="2",vx="1",delta=delta,torque=t,p_into_element=a,
                p_to_load=b,stored_rate=s,loss_rate=d)
def no(reason,x,v):
    return dict(reason=reason,x=x,vx=v,delta=None,torque=None,p_into_element=None,
                p_to_load=None,stored_rate=None,loss_rate=None)
loaded=yes("1/2","4","4","2","3/2","1/2")
rows=dict(loaded=loaded,mirrored=loaded,equal_speed=yes("1/2","3","3","3","0","0"),
          same_motor_other_load=yes("-1/2","-3","-3","-3","0","0"),
          blocked=yes("1/2","5","5","0","3","2"),
          release=yes("1/2","1","1","2","-3","2"),
          missing_output=no("load_unobserved","2","1"),
          asynchronous=no("pair_unbound","2","1"),other_epoch=no("pair_unbound","2","1"),
          no_engagement=no("elastic_model_unqualified","2","1"),
          wrong_model=no("wrong_transform",None,None),invalid_ratio=no("wrong_transform",None,None))
# At x'=1, rotor speed 4 and rigid load speed 1 give total kinetic energy 11/2.
# At motor speed 1, load speed 1/4 gives energy 11/32; double yields 11/16.
if p!=dict(rows=rows,inertia=dict(rotor="1/2",motor_referred="11/16",rotor_at_load="8",locked_load_referred="11")):
    raise SystemExit("Z021 independent hand-witness mismatch")
print("Z021 hand-check: six qualified and six rejected cards")
