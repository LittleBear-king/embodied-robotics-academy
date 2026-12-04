import json
import sys
from pathlib import Path

def row(a,b,i,role="eligible"):
    return dict(status=role,appearance_c0=a,appearance_c1=b,interaction=i)

complete={"K":row(-4,-1,3),"L":row(-2,0,2),"M":row(-1,1,2),"N":row(-1,1,2)}
missing=complete|{"M":row(None,1,None,"missing_score")}
other=complete|{"M":row(None,1,None,"different_light")}
want=dict(
  cells=dict(a0c0="7",a1c0="5",a0c1="9/2",a1c1="19/4"),
  complete=dict(rows=complete,observed_c0="-2",planned_c0_band=["-2","-2"],observed_pairs=4),
  missing_m=dict(rows=missing,observed_c0="-7/3",planned_c0_band=["-13/4","-3/4"],observed_pairs=3),
  confounded_m=dict(rows=other,observed_c0="-7/3",planned_c0_band=["-13/4","-3/4"],observed_pairs=3),
  summary=dict(appearance_c0="-2",appearance_c1="1/4",contact_a0="-5/2",
               contact_a1="-1/4",both_vs_base="-9/4",interaction="9/4"))
if json.loads(Path(sys.argv[1]).read_bytes()) != want:
    raise SystemExit("independent blocked-factor/eligibility table mismatch")
print("four blocks, six contrasts, and separate missing/light failure witnesses")
