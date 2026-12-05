"""Independent answer key: identities and fixed paper sums, not the generating recursion."""
import json
import sys
from pathlib import Path

def row(s,a,t,o,*r):
    return dict(status=s,accepted=a,target=t,observed=o,changed=list(r))
A="outer_clamp"; B="current_target_clamp"; R="reported"
rows=dict(outer=row(R,"3","3","11/4",A),inner=row(R,"3","2","7/4",B),both=row(R,"3","2","7/4",A,B),
          neither=row(R,"2","2","1"),mirrored=row(R,"-3","-2","-7/4",A,B),
          equal_bound=row(R,"2","2","2"),measured_above_target=row(R,"3","2","9/4",A,B),
          no_status=row("downstream_limit_unknown","3",None,None),asynchronous=row("unpaired_observation","3","2",None,B),
          tripped=row("fault_path","3",None,None),no_measurement=row("missing_observation","3","2",None,B),
          wrong_unit=row("schema_unqualified",None,None,None))
def trace(a,b,c):
    return dict(state=a.split(),output=b.split(),end=c)
answer=dict(rows=rows,errors="2 2 2 2 -1 -1 -1 -1 -1".split(),
            plain=trace("0 2 4 6 8 7 6 5 4","0 2 2 2 2 2 2 2 2","3"),
            local_projection=trace("0 2 3 3 3 2 1 0 -1","0 2 2 2 2 2 1 0 -1","-2"),
            downstream_projection=trace("0 2 2 2 2 1 0 -1 -2","0 2 2 2 2 1 0 -1 -2","-2"),
            vector=dict(scales="3/5",projected=["9/5","12/5"]))
if json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))!=answer:
    raise SystemExit("Z025 independent limits and trace mismatch")
print("Z025 hand check: 12 ledger cards, 3 traces, one vector budget")
