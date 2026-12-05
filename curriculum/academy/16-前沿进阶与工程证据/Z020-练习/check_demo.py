"""Independent answer reconstructed in hundredths of a teaching force unit."""
import json
import sys
from fractions import Fraction as F
from pathlib import Path

p=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
def pair(a,b):
    return [str(F(a,100)),str(F(b,100))]
def yes(a,b,c,d,status):
    return dict(reason="eligible",estimate=pair(a,b),residual=pair(c,d),verdict=status)
rows=dict(good=yes(800,800,-20,20,"within"),
          wide=yes(19*38,21*42,722-820,882-780,"unresolved"),
          signed=yes(-21*22,-19*18,-462+380,-342+420,"within"),
          outside=yes(1200,1200,380,420,"outside"),
          boundary=yes(800,800,100,100,"within"))
for k,r in (("actor_swap","mismatched_actor"),("frame_swap","mismatched_frame"),("wrong_unit","mismatched_unit"),
            ("cal_swap","mismatched_calibration"),("clock_swap","mismatched_clock"),("broken_bytes","bytes_unbound"),
            ("wrong_role","mismatched_role"),("shared_ref","reference_unqualified"),("missing_ref","reference_unqualified"),
            ("overlap_only","event_not_contained")):
    rows[k]=dict(reason=r,estimate=None,residual=None,verdict=None)
if p!=dict(schema="Z020-teaching-v1",tolerance="1",rows=rows):
    raise SystemExit("Z020 independent decision/interval mismatch")
print("Z020 independent 5 eligible records (1 undecided verdict), 10 ineligible records")
