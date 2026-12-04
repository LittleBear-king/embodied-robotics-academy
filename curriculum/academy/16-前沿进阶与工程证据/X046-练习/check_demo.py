import json
import sys
from pathlib import Path

def row(a,b,role,states,change,passes):
    trace=[None if x=="?" else x for x in states.split()]
    return dict(a=a,b=b,role=role,trace=trace,at_three=trace[3],
                delta_vs_baseline=change,passed=passes)

want={
 "base":row("1/2","1","baseline","0 1 3/2 7/4 15/8","0",False),
 "lower":row("2/5","1","retention_only","0 1 7/5 39/25 203/125","-19/100",False),
 "upper":row("3/5","1","retention_only","0 1 8/5 49/25 272/125","21/100",True),
 "extended":row("7/10","1","retention_only","0 1 17/10 219/100 2533/1000","11/25",True),
 "input_changed":row("1/2","11/10","input_changed","0 11/10 33/20 77/40 33/16","7/40",True),
 "missing_at_three":row("1/2","1","baseline","0 1 3/2 ? 15/8",None,None),
}
if json.loads(Path(sys.argv[1]).read_bytes())!=want:
    raise SystemExit("independent state/cutoff/qualification mismatch")
print("six exact paper traces, deadline, fixed-input scope and missing witness verified")
