"""Symbolic classroom contract, not a loader, parser, or relocator."""
from itertools import product
import json
from sys import argv

SHAPES={
 "old": (("root","duration","unsigned","cell-A"),),
 "moved": (("root","other","unsigned","cell-A"),("root","duration","unsigned","cell-B")),
 "signed": (("root","duration","signed","cell-A"),),
 "missing": (("root","other","unsigned","cell-A"),),
 "duplicate": (("root","duration","unsigned","cell-A"),("root","duration","unsigned","cell-B")),
}
UNITS={"old":"us","moved":"ns"}

def validate(name,dictionary,readings,unit,evidence):
    if name not in SHAPES or dictionary!=SHAPES[name]:
        return ["unknown","table_scope"]
    fields=[(kind,cell) for root,member,kind,cell in dictionary
            if (root,member)==("root","duration")]
    if len(fields)!=1:
        return ["unknown","missing_or_ambiguous"]
    kind,cell=fields[0]
    if kind!="unsigned":
        return ["unknown","representation"]
    if name not in UNITS or unit!=UNITS[name]:
        return ["unknown","semantic_contract"]
    if cell not in readings or type(readings[cell]) is not int or readings[cell]<0:
        return ["unknown","incomplete_value"]
    v=readings[cell]*(1000 if unit=="us" else 1)
    if evidence not in ("saved","loss_witness","pending"):
        raise ValueError("paper evidence")
    return ["eligible",evidence,v]

def report():
    def need(ok,label):
        if not ok:
            raise ValueError(label)
    good={"cell-A":99,"cell-B":7}
    def one(name,unit,values=good,outcome="saved"):
        return validate(name,SHAPES.get(name,()),values,unit,outcome)
    cards={
       "old":one("old","us",{"cell-A":5}),
       "moved":one("moved","ns"),
       "old_cell_only":one("moved","ns",{"cell-A":99}),
       "unknown":one("unknown","ns"),
       "signed":one("signed","ns"),
       "missing":one("missing","ns"),
       "duplicate":one("duplicate","ns"),
       "wrong_unit":one("moved","us"),
       "loss":one("moved","ns",outcome="loss_witness"),
       "unresolved":one("moved","ns",outcome="pending"),
    }
    need(cards["old"]==["eligible","saved",5000] and cards["moved"]==["eligible","saved",7],"examples")
    need(sum(v[0]=="unknown" for v in cards.values())==6,"unknowns")
    need(cards["loss"]==["eligible","loss_witness",7] and cards["unresolved"]==["eligible","pending",7],"results")
    n=0
    for name,unit,complete,evidence in product((*SHAPES,"unknown"),("us","ns"),(False,True),
                                              ("saved","loss_witness","pending")):
        readings=good if complete else {"cell-A":99}
        actual=one(name,unit,readings,evidence)
        if name=="old" and unit=="us":
            want=["eligible",evidence,99000]
        elif name=="moved" and unit=="ns" and complete:
            want=["eligible",evidence,7]
        else:
            want=None
        need(actual==want if want else actual[0]=="unknown","table validation")
        n+=1
    return {"cards":cards,"grids":n,"mode":"offline-symbolic"}

if __name__=="__main__":
    if argv[1:]!=["--report"]:
        raise SystemExit("supply --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
