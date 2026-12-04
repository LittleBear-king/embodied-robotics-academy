import json
import sys
from pathlib import Path
names="甲0 乙0 丙0 甲1 乙1 丙1".split()
shuffle="丙0 甲0 乙0 丙1 甲1 乙1".split()

def row(d,y,total,order,aux,reads):
    return dict(values={key:dict(d=v,value=o) for key,v,o in zip(names,d,y)},
                total=total,order=order,diagnostic=aux,public_reads=reads)

d=[1,4,2,5,3,0]
y=[9,22,30,13,21,28]
want={
 "base":{"public":row(d,y,123,names,0,6),"identity":row(d,y,123,names,0,0)},
 "shuffle":{"public":row([4,2,1,3,0,5],[12,20,29,11,18,33],123,shuffle,0,6),
            "identity":row(d,y,123,shuffle,0,0)},
 "aux":{"public":row([1,4,5,3,0,1],[9,22,33,11,18,29],122,names,1,7),
        "identity":row(d,y,123,names,1,0)},
}
result=json.loads(Path(sys.argv[1]).read_bytes())
if result!=want:
    raise SystemExit("independent identity/draw/output/aggregate mismatch")
print("six hand-derived route/scenario rows; per-visit bindings and cursor counts verified")
