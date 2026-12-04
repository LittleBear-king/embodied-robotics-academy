"""Fictional review cards. Not an eBPF validator, loader or collection tool."""
import json
from itertools import product
from sys import argv

SAFE_RULES=("known_shape","bounded_table","owned_ticket","known_reader")

def decide(facts, receipt):
    checked=[]
    for name in SAFE_RULES:
        value=facts.get(name)
        if value is not True:
            return {"terminal":"no_publication","reason":name,
                    "audit":"unknown" if value is None else "rejected","checked":checked,
                    "counted_loss":False}
        checked.append(name)
    if receipt not in ("finished","explicit_loss","no_confirmation"):
        raise ValueError("fictional receipt contract")
    return {"terminal":"eligible","reason":receipt,
            "audit":{"finished":"confirmed","explicit_loss":"known_loss",
                     "no_confirmation":"unresolved"}[receipt],
            "checked":checked,"counted_loss":receipt=="explicit_loss"}

def report():
    def need(ok,label):
        if not ok:
            raise ValueError(label)
    base=dict.fromkeys(SAFE_RULES,True)
    cards={
      "good":decide(base,"finished"),
      "loss":decide(base,"explicit_loss"),
      "pending":decide(base,"no_confirmation"),
      "shape_unknown":decide(dict(base,known_shape=None),"finished"),
      "range_false":decide(dict(base,bounded_table=False),"explicit_loss"),
      "unowned":decide(dict(base,owned_ticket=False),"finished"),
      "reader_unknown":decide(dict(base,known_reader=None),"explicit_loss"),
      "two_issues":decide(dict(base,bounded_table=False,known_reader=None),"no_confirmation"),
    }
    need([cards[n]["audit"] for n in ("good","loss","pending")]==["confirmed","known_loss","unresolved"],"receipts")
    need([n for n,c in cards.items() if c["counted_loss"]]==["loss"],"loss definition")
    need(cards["two_issues"]["reason"]=="bounded_table","first insufficient condition")
    n=0
    for shape,bounded,owner,reader,r in product((True,False,None),(True,False,None),(True,False,None),
             (True,False,None),("finished","explicit_loss","no_confirmation")):
        values=(shape,bounded,owner,reader)
        result=decide(dict(zip(SAFE_RULES,values)),r)
        sufficient=values==(True,True,True,True)
        need((result["terminal"]=="eligible")==sufficient,"only complete evidence")
        need(result["counted_loss"]==(sufficient and r=="explicit_loss"),"loss independent")
        if not sufficient:
            need(len(result["checked"])==next(i for i,v in enumerate(values) if v is not True),"prefix")
        n+=1
    return {"cards":cards,"grids":n,"mode":"offline-fictional"}

if __name__=="__main__":
    if argv[1:]!=["--report"]:
        raise SystemExit("supply --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
