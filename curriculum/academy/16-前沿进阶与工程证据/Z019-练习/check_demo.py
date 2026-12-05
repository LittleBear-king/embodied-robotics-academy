"""Independent arithmetic/qualification answer from the classroom cards."""
import json
import sys
from pathlib import Path

def check(x,why):
    if not x:
        raise SystemExit(why)

p=json.loads(Path(sys.argv[1]).read_text())
review = dict(D=("eligible",2,"3/2","2","3/2","fail"),
              E=("eligible",3,"0","0","0","pass"))
for cid,why in (("D-copy","shared_fit_or_tune_origin"),("C-reused","already_seen"),
                ("suffix","state_unqualified"),("two-sided","future_support"),
                ("changed-transform","contract_mismatch"),("fit-derived-window","shared_fit_or_tune_origin")):
    review[cid]=(why,None,None,None,None,None)
fields=("reason","n","mae","maximum","mean_signed","verdict")
# Every nonzero source pair has y/x=2, so the common slope is 2.
check(p==dict(theta="2",threshold="1",fit_rows=4,rows={k:dict(zip(fields,v)) for k,v in review.items()},
              row_mae="3/5",trace_mae="3/4",census=dict(eligible=2,rejected=6)),"independent answer mismatch")
print("Z019 independent two-trace and six-reject check passed")
