"""Independent arithmetic: equal torques via split geometry, work triangle and follower."""
import json
import sys
from pathlib import Path

def yes(d,t,a,b,e,m):
    return dict(reason="eligible",equivalent="2",delta=d,torque=t,first=a,second=b,energy=e,midpoint=m)
def no(reason):
    return dict(reason=reason,equivalent=None,delta=None,torque=None,first=None,second=None,energy=None,midpoint=None)
rows=dict(primary=yes("2","4","2/3","4/3","4","7/3"),
          swapped=yes("2","4","4/3","2/3","4","5/3"),
          sign=yes("-2","-4","-2/3","-4/3","4","-1/3"),
          zero=yes("0","0","0","0","0","1"),mismatch=no("time_binding_missing"),
          intermediate_inertia=no("internal_torque_not_shared"),missing_zero=no("unloaded_zero_unknown"),
          out_of_domain=no("linear_domain_unqualified"),no_output=no("output_angle_missing"))
want=dict(rows=rows,assumption_change=dict(parallel_stiffness="9",parallel_torque="18",
                                           branch1_local_torque="4",branch2_local_torque="3",midpoint_net="1"),
          follower_ratio=dict(static="1",w1="4/3",w2=None,w3="-4/5"))
if json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))!=want:
    raise SystemExit("Z028 independent spring geometry/energy/control-boundary check")
print("Z028 hand-check: 4 qualified series cards, 5 deferrals, topology and follower")
