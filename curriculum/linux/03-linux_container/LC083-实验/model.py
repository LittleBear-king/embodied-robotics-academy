"""Paper zones only; names never become filesystem paths."""
import json
from pathlib import Path

def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def replay(doc, events):
    if doc["root_mode"] != "ro":
        raise ValueError("root policy not qualified")
    epoch,limit = doc["initial_epoch"],doc["temp_limit"]
    if type(epoch) is not int or epoch < 0 or type(limit) is not int or limit < 0:
        raise ValueError("bad policy")
    root, temp, results = doc["root"].copy(), {}, []
    for op, target, zone, name, amount in events:
        if type(target) is not int or target < 0 or type(amount) is not int:
            raise ValueError("bad coordinates")
        if op == "restart":
            valid = zone == name == "" and amount == 0
        elif op in ("read","write"):
            valid = zone in ("root","temp") and type(name) is str and bool(name)
            valid = valid and (amount == 0 if op=="read" else amount > 0)
        else:
            valid = False
        if not valid:
            raise ValueError("bad operation")
        if target != epoch:
            results.append(("foreign",None))
            continue
        if op == "restart":
            epoch += 1
            temp.clear()
            results.append(("new_epoch",epoch))
        elif op == "read":
            value = (root if zone=="root" else temp).get(name)
            results.append(("absent" if value is None else "read",value))
        elif zone == "root":
            results.append(("deny_root",None))
        elif sum(temp.values())-temp.get(name,0)+amount > limit:
            results.append(("deny_budget",None))
        else:
            temp[name] = amount
            results.append(("stored",amount))
    return epoch,root,temp,results

if __name__=="__main__":
    d=load()
    epoch,root,temp,log=replay(d,d["events"])
    for i,row in enumerate(log,1):
        print(i,*row)
    print("final",epoch,root,temp)
    print("real_root_and_temp=NOT_RUN")
