import json
import sys
from pathlib import Path

def row(base,seen,delta,status="eligible"):
    return dict(base=base,seen=seen,delta=delta,qualifier=status)

def ready(rows,band,p,f,state,bad=()):
    return dict(rows=dict(zip("ABCD",rows)),gain_band=band.split(),
                observed_guard_violations=list(bad),feasible_pass=p,feasible_fail=f,state=state)

core=[row(6,7,"1/8"),row(6,6,"0"),row(4,3,"-1/8")]
want=dict(
 complete=ready(core+[row(4,5,"1/8")],"1/32 1/32",1,0,"accept"),
 guard=ready([row(6,8,"1/4"),row(6,8,"1/4"),row(4,2,"-1/4"),row(4,6,"1/4")],
             "1/8 1/8",0,1,"reject",("C",)),
 missing=ready(core+[row(4,None,None,"missing")],"-1/8 1/8",4,5,"unresolved"),
 incompatible=ready(core+[row(4,5,None,"wrong_contract")],"-1/8 1/8",4,5,"not_comparable"),
 zero=ready([row(6,6,"0"),row(6,6,"0"),row(4,4,"0"),row(4,4,"0")],"0 0",0,1,"reject"),
)
if json.loads(Path(sys.argv[1]).read_bytes())!=want:
    raise SystemExit("independent migration qualification/guard/completion mismatch")
print("five scorecards; exact gains, nine optional completions, and distinct scope/guard checked")
