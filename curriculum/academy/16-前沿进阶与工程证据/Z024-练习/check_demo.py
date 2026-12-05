"""Fixed arithmetic witnesses independently calculated on paper."""
import json
import sys
from pathlib import Path

def yes(kind,fr,a,p0,p1,lim):
    return dict(reason=kind,friction=fr,a=a,friction_power=[p0,p1],max_static=lim)
def no(kind):
    return dict(reason=kind,friction=None,a=None,friction_power=None,max_static=None)
def rest(fr):
    return yes("stick_admissible",fr,"0","0","0","6")
def launch(fr,a,lim):
    return yes("launch_one_sided_branch",fr,a,"0","0",lim)
rows=dict(bare=rest("0"),mid=rest("-5"),edge=rest("-6"),launch=launch("-4","3/2","6"),
          mirror_launch=launch("4","-3/2","6"),slip_positive=yes("slip","-4","1/2","-8","-4","6"),
          slip_negative=yes("slip","4","2","-8","-4","6"),low_normal=launch("-2","3/2","3"),
          zero_friction_power=rest("5"),ambiguous=no("velocity_branch_unresolved"),
          crosses_zero=no("velocity_branch_unresolved"),no_v=no("velocity_unknown"),
          wrong_pair=no("unpaired"),missing_normal=no("contact_unqualified"),not_contact=no("contact_unqualified"))
# Momentum 4 / friction 4 -> 1 time; triangular speed area 1;
# whole starting kinetic energy is dissipated, 2*2^2/2 = 4.
answer=dict(rows=rows,stop=dict(stop="1",distance="1",velocity="0",friction_work="-4"),
            vector=dict(diagonal=False,edge=True,inside=True))
if json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))!=answer:
    raise SystemExit("Z024 independent case mismatch")
print("Z024 hand check: fifteen cards, three friction-disc points, one split interval")
