import json
import sys
from pathlib import Path

raw=json.loads(Path(sys.argv[1]).read_text())
m="matched"; x="mismatch"
base=[2,5,7,10]
want={
    "base":(m,m,m,m,base,True),
    "member_order":(m,m,m,m,base,True),
    "unknown_source":("unknown",m,m,m,base,False),
    "wrong_source":(x,m,m,m,base,False),
    "swapped_coefficients":(m,x,m,m,[2,7,5,10],False),
    "missing_bias":(m,m,"missing","missing_roles",None,False),
    "short_weight":(m,x,m,"invalid",None,False),
    "different_bias":(m,m,x,m,[3,6,8,11],False),
}
if set(raw)!=set(want):
    raise SystemExit("eight scenario identities required")
for k,(origin,w,b,shape,probes,ok) in want.items():
    expected=dict(source=origin,content={"W":w,"B":b},shape=shape,paper_outputs=probes,eligible=ok)
    if raw[k]!=expected:
        raise SystemExit("independent proof mismatch: "+k)
print("eight provenance/member/probe scenarios verified")
