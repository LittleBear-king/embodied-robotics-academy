"""Pure paper role and identity matching; nothing observes real systems."""
import json
from itertools import product
from sys import argv

TARGET=("view-A",7,13)
ROLE={"paper-notify":("focus","writer"),"paper-handoff":("destination","origin")}

def select(record):
    kind,complete,roles=record
    if kind not in ROLE or complete is not True:
        return ["unknown","contract_or_coverage"]
    focus,other=ROLE[kind]
    value=roles.get(focus)
    if not isinstance(value,tuple) or len(value)!=3 or any(x is None for x in value):
        return ["unknown","identity"]
    view,num,generation=value
    if (type(view) is not str or not view or type(num) is not int or num<=0 or
            type(generation) is not int or generation<0):
        return ["unknown","identity"]
    return ["match","target_role"] if value==TARGET else ["exclude","other_identity"]

def naive(record):
    _,_,roles=record
    return any(isinstance(v,tuple) and len(v)==3 and v[1]==7 for v in roles.values())

def report():
    def need(ok,label):
        if not ok:
            raise ValueError(label)
    x=("view-A",9,14)
    reused=("view-A",7,19)
    foreign=("view-B",7,13)
    cases={
      "notify":("paper-notify",True,{"focus":TARGET,"writer":x}),
      "writer_only":("paper-notify",True,{"focus":x,"writer":TARGET}),
      "destination":("paper-handoff",True,{"destination":TARGET,"origin":x}),
      "origin_only":("paper-handoff",True,{"destination":x,"origin":TARGET}),
      "reused":("paper-notify",True,{"focus":reused}),
      "foreign_view":("paper-notify",True,{"focus":foreign}),
      "missing_epoch":("paper-notify",True,{"focus":("view-A",7,None)}),
      "missing_role":("paper-handoff",True,{"origin":TARGET}),
      "wrong_kind":("paper-unknown",True,{"focus":TARGET}),
      "incomplete":("paper-notify",False,{"focus":TARGET}),
      "bool":("paper-notify",True,{"focus":("view-A",True,13)}),
    }
    answers={k:{"paper":select(v),"numeric_only":naive(v)} for k,v in cases.items()}
    need([k for k,a in answers.items() if a["paper"][0]=="match"]==["notify","destination"],"matches")
    need([k for k,a in answers.items() if a["paper"][0]=="exclude"]==
         ["writer_only","origin_only","reused","foreign_view"],"excludes")
    need(sum(a["numeric_only"] for a in answers.values())==10,"naive")
    ids=(None,TARGET,x,reused,foreign,("view-A",7,None))
    grids=0
    for kind,full,f,o in product(("paper-notify","paper-handoff","paper-unknown"),(True,False),range(6),range(6)):
        focus,other=ROLE.get(kind,("focus","writer"))
        got=select((kind,full,{focus:ids[f],other:ids[o]}))[0]
        expect=("unknown" if not full or kind=="paper-unknown" or f in (0,5)
                else "match" if f==1 else "exclude")
        need(got==expect,"grid")
        grids+=1
    return {"cases":answers,"grids":grids,"mode":"offline-synthetic"}

if __name__=="__main__":
    if argv[1:]!=["--report"]:
        raise SystemExit("supply --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
