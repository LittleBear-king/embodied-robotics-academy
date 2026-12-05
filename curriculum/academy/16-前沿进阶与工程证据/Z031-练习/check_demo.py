"""Independent paper answers from level-arm and height-arm torque decomposition."""
import json
import sys
from pathlib import Path

def yes(c,p,o,total,fl,res):
    return dict(reason="eligible",contact_c=c.split(),contact_p=["0","0","0"],total_c=c.split(),
                total_p=p.split(),total_o=o.split(),total_force=total.split(),friction=fl,moment_residual=res.split())

def no(r):
    return dict(reason=r,contact_c=None,contact_p=None,total_c=None,total_p=None,total_o=None,
                total_force=None,friction=None,moment_residual=None)
rows=dict(normal=yes("-15 -12 3","-12 -6 0","-12 -6 3","2 -1 0","inside","0 0 0"),
          boundary=yes("-12 -15 6","-12 -6 0","-12 -6 6","3 0 0","boundary","-12 -15 6"),
          outside=yes("-12 -18 8","-12 -6 0","-12 -6 8","4 0 0","outside","-12 -18 8"),
          zero_sum_force=yes("-12 -6 0","-12 -6 0","-12 -6 0","0 0 0","inside","-12 -6 0"),
          offset_requirement=yes("-15 -12 3","-12 -6 0","-12 -6 3","2 -1 0","inside","-2 1 -6"),
          negative_normal=no("normal_contact_unqualified"),uncertain_contact=no("normal_contact_unqualified"),
          local_couple=no("not_a_point_force"),wrong_frame=no("frame_unqualified"),
          wrong_time=no("time_unqualified"),lost_point=no("point_unqualified"))
if json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))!=dict(rows=rows,physical_context="paper_only"):
    raise SystemExit("Z031 independent wrench card mismatch")
print("Z031 hand check: eleven cards, translated moments, unilateral/friction distinction")
