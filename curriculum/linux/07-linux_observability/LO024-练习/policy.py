"""In-memory exercise for a fictional observation contract. No system access."""
import json
from itertools import product
from sys import argv

RULE=("paper-approved@2","run-4","view-A","duck@7","receiver","notice","team-paper")
FIELDS={"stage","outcome"}

def evaluate(card, active=RULE[0]):
    key,fields,tick=card
    if len(key)!=len(RULE) or any(type(x) is not str or not x for x in key):
        return ["hold","unknown_identity"]
    if type(tick) is not int or tick<0 or any(type(x) is not str for x in fields):
        return ["hold","invalid_shape"]
    if key[0]!=active or active!=RULE[0]:
        return ["deny","policy_version"]
    if not 10<=tick<20:
        return ["deny","window"]
    if key[1:]!=RULE[1:]:
        return ["deny","target_role_or_route"]
    if len(set(fields))!=len(fields) or not set(fields)<=FIELDS:
        return ["deny","field_scope"]
    return ["allow","exact_contract"]

def report():
    def need(ok,label):
        if not ok:
            raise ValueError(label)
    def edit(i,v):
        k=list(RULE); k[i]=v; return tuple(k)
    cards={
        "baseline":evaluate((RULE,("stage","outcome"),10)),
        "empty_fields":evaluate((RULE,(),19)),
        "expired":evaluate((RULE,("stage",),20)),
        "before_window":evaluate((RULE,("stage",),9)),
        "wrong_version":evaluate((edit(0,"paper-approved@1"),("stage",),10)),
        "wrong_run":evaluate((edit(1,"run-3"),("stage",),10)),
        "wrong_view":evaluate((edit(2,"view-B"),("stage",),10)),
        "wrong_epoch":evaluate((edit(3,"duck@8"),("stage",),10)),
        "wrong_role":evaluate((edit(4,"sender"),("stage",),10)),
        "wrong_type":evaluate((edit(5,"handoff"),("stage",),10)),
        "wrong_route":evaluate((edit(6,"other-paper"),("stage",),10)),
        "extra_field":evaluate((RULE,("stage","payload"),10)),
        "unknown_identity":evaluate((edit(3,None),("stage",),10)),
        "duplicate_field":evaluate((RULE,("stage","stage"),10)),
        "superseded":evaluate((RULE,("stage",),10),"paper-approved@3"),
        "wrong_shape":evaluate((RULE,("stage",),True)),
    }
    need([k for k,v in cards.items() if v[0]=="allow"]==["baseline","empty_fields"],"allows")
    need(sum(v[0]=="deny" for v in cards.values())==12,"denies")
    need(sum(v[0]=="hold" for v in cards.values())==2,"holds")
    total=0
    for bits in product((False,True),repeat=9):
        k=tuple(v if b else "other" for b,v in zip(bits,RULE))
        res=evaluate((k,("stage",) if bits[7] else ("payload",), 10 if bits[8] else 20))
        need((res[0]=="allow")==all(bits),"conjunction")
        total+=1
    return {"cards":cards,"grids":total,"mode":"offline-synthetic"}

if __name__=="__main__":
    if argv[1:]!=["--report"]:
        raise SystemExit("supply --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
