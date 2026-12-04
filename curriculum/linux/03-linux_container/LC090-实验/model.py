"""Evidence ledger for paper receipts only; no system or network interfaces."""
import json
from pathlib import Path

def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def baseline(d):
    return [[name,d["policy"],d["now"].copy(),result] for name,result in d["required"].items()]

def audit(d,rows):
    chosen=d["now"]
    if chosen[0]!=d["accepted_image"]:
        return "deny:target",()
    by_gate={}
    for gate,policy,identity,result in rows:
        if gate not in d["required"]:
            raise ValueError("unknown gate")
        if type(identity) is not list or len(identity)!=4 or type(identity[3]) is not int:
            raise ValueError("invalid receipt identity")
        if policy==d["policy"] and identity==chosen:
            by_gate.setdefault(gate,[]).append(result)
    failed=[]
    for gate,expected in sorted(d["required"].items()):
        values=by_gate.get(gate,[])
        if not values:
            failed.append(gate+":unproven")
        elif len(values)>1:
            failed.append(gate+":conflict")
        elif values[0]!=expected:
            failed.append(gate+":denied")
    return ("blocked",tuple(failed)) if failed else ("paper_ready",())

def recover(d,first,second):
    before=audit(d,first)
    if before[0]=="paper_ready":
        return before,"not_needed"
    return before,"paper_recovery" if audit(d,second)[0]=="paper_ready" else "unproven"

if __name__=="__main__":
    d=load()
    clean=baseline(d)
    print("baseline",*audit(d,clean))
    for tag,gate,identity in d["faults"]:
        rows=[[g,p,identity if g==gate else k,r] for g,p,k,r in clean]
        print(tag,*recover(d,rows,clean))
    print("real_hardening_and_recovery=NOT_RUN")
