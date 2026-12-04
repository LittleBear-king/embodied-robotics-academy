import json
from pathlib import Path
import sys

def row(status,at,success,unused=0):
    return dict(status=status,at=at,success=success,unused=unused)

ref={"甲":row("success",2,True), "乙":row("success",4,True),
     "丙":row("failure",3,False,1), "丁":row("deadline",4,False,1),
     "戊":row("external",2,None), "己":row("missing",2,None,1),
     "庚":row("failure",2,False), "辛":row("deadline",4,False)}
wrong=ref|{"乙":row("deadline",4,False)}
other=ref|{"丁":row("success",5,True),"辛":row("missing",5,None)}

want={
 "reference":dict(rows=ref,horizon=4,deadline_first=False,planned=8,known=6,
  known_rate="1/3",bounds=["1/4","1/2"],
  counts=dict(success=2,failure=2,deadline=2,missing=1,external=1)),
 "wrong_priority":dict(rows=wrong,horizon=4,deadline_first=True,planned=8,known=6,
  known_rate="1/6",bounds=["1/8","3/8"],
  counts=dict(success=1,failure=2,deadline=3,missing=1,external=1)),
 "different_scope":dict(rows=other,horizon=5,deadline_first=False,planned=8,known=5,
  known_rate="3/5",bounds=["3/8","3/4"],
  counts=dict(success=3,failure=2,missing=2,external=1)),
}

got=json.loads(Path(sys.argv[1]).read_bytes())
if got!=want:
    raise SystemExit("hand-derived per-episode and ratio table mismatch")
print("three contracts x eight episode rows; stops, missing and exact bounds checked")
