import argparse
from collections import Counter
from fractions import Fraction as F
import json
from pathlib import Path

BASE={p+str(i):(c,s,p+str(i),t) for p,c,s,t in (
    ("A","R","O",0),("B","B","S",1),("C","R","S",1),("D","B","O",0)) for i in (1,2)}
DIAGONAL="A1 A2 B1 B2".split()
CROSSED="C1 C2 D1 D2".split()

def audit(table,train,test):
    train_atoms=({table[k][0] for k in train},{table[k][1] for k in train})
    train_combo={table[k][:2] for k in train}
    train_source={table[k][2] for k in train}
    rows={}
    correct={"shape":0,"color":0}
    measured=0
    for k in test:
        c,s,g,t=table[k]
        if c is None or s is None:
            status="unknown_factor"
        elif g in train_source:
            status="source_overlap"
        elif c not in train_atoms[0] or s not in train_atoms[1]:
            status="new_atom"
        elif (c,s) in train_combo:
            status="seen_pair"
        else:
            status="new_pair"
        shape=color=None
        if status in ("seen_pair","new_pair"):
            shape=int((s=="S")==t)
            color=int((c=="B")==t)
            measured+=1
            correct["shape"]+=shape
            correct["color"]+=color
        rows[k]=dict(atoms=[c,s],source=g,status=status,shape=shape,color=color)
    status_counts=dict(Counter(r["status"] for r in rows.values()))
    return dict(train=train,test=test,rows=rows,scored=measured,
                counts=status_counts,pure=status_counts=={"new_pair":len(test)},
                conditional={k:str(F(v,measured)) if measured else None for k,v in correct.items()},
                bands={k:[str(F(v,len(test))),str(F(v+len(test)-measured,len(test)))]
                       for k,v in correct.items()})

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    dest=p.parse_args().new_dir
    report=dict(seen_samples=audit(BASE,["A1","B1"],["A2","B2"]),
                unseen_combo=audit(BASE,DIAGONAL,CROSSED),
                shared_source=audit(BASE|{"D2":("B","O","A1",0)},DIAGONAL,CROSSED),
                unknown_shape=audit(BASE|{"D2":("B",None,"D2",0)},DIAGONAL,CROSSED),
                unseen_color=audit(BASE|{"D2":("G","O","D2",0)},DIAGONAL,CROSSED))
    dest.mkdir()
    (dest/"report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
