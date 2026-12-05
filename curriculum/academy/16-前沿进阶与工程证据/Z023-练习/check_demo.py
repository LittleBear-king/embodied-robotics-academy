"""Independent hand calculation by using the signed gap and the nearest admissible move."""
import json
import sys
from pathlib import Path

p=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
def lines(s):return s.split()
# From the positive wall at input three, gaps at two and one are zero and negative one;
# neither pushes the output from two. Only the next input zero pushes it down to one.
# The lower branch mirrors that construction, except the launch state is fixed at zero.
known=dict(x=lines("0 3 2 1 0 -3 -2 -1 0 3"),play=lines("0 2 2 2 1 -2 -2 -2 -1 2"),
           dead=lines("0 2 1 0 0 -2 -1 0 0 2"),
           zero_width=lines("0 3 2 1 0 -3 -2 -1 0 3"),narrow_roundtrip=lines("2 2 2"),
           unknown_state_box=[lines("-1 1"),lines("-1/2 1"),lines("2 2"),lines("2 2")],
           cases=dict(direct=dict(reason="admitted_path",result=lines("0 0")),
                      detour=dict(reason="admitted_path",result=lines("0 2 1")),
                      unknown_intermediate=dict(reason="missing_path_certificate",result=None),
                      distinct_epoch=dict(reason="missing_path_certificate",result=None)))
if p!=known: raise SystemExit("Z023 independent trajectory/qualification witness mismatch")
print("Z023 hand-check: full branch loop, interval launch, narrow loop and four path cards")
