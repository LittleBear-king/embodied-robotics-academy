import json
import sys
from pathlib import Path

def row(c,s,g,st,x,y):
    return dict(atoms=[c,s],source=g,status=st,shape=x,color=y)

def scenario(train,test,rows,counts,pure,scored,sh,co,sh_band,co_band):
    return dict(train=train.split(),test=test.split(),rows=rows,counts=counts,pure=pure,scored=scored,
                conditional=dict(shape=sh,color=co),bands=dict(shape=sh_band.split(),color=co_band.split()))

left="A1 A2 B1 B2"
right="C1 C2 D1 D2"
core={"C1":row("R","S","C1","new_pair",1,0),"C2":row("R","S","C2","new_pair",1,0),
      "D1":row("B","O","D1","new_pair",1,0)}
want=dict(
    seen_samples=scenario("A1 B1","A2 B2",
               {"A2":row("R","O","A2","seen_pair",1,1),"B2":row("B","S","B2","seen_pair",1,1)},
               {"seen_pair":2},False,2,"1","1","1 1","1 1"),
    unseen_combo=scenario(left,right,core|{"D2":row("B","O","D2","new_pair",1,0)},
                {"new_pair":4},True,4,"1","0","1 1","0 0"),
)
for case,r,flag in (
    ("shared_source",row("B","O","A1","source_overlap",None,None),"source_overlap"),
    ("unknown_shape",row("B",None,"D2","unknown_factor",None,None),"unknown_factor"),
    ("unseen_color",row("G","O","D2","new_atom",None,None),"new_atom")):
    want[case]=scenario(left,right,core|{"D2":r},
                       {"new_pair":3,flag:1},False,3,"1","0","3/4 1","0 1/4")
if json.loads(Path(sys.argv[1]).read_bytes())!=want:
    raise SystemExit("hand-built atom/pair/provenance/score table mismatch")
print("five paper train/test plans, independent atom and compound, source and score checks")
