import json
from pathlib import Path

def effective(model, node, controller):
    nodes=model["nodes"]
    if controller not in model["controllers"]:
        return "unknown-controller",None
    path=[]
    used=set()
    while node is not None:
        if node in used or node not in nodes:
            return "invalid-path",None
        used.add(node)
        path.append(nodes[node])
        node=nodes[node]["parent"]
    for child,parent in zip(path,path[1:]):
        if controller not in parent["passes"] or controller not in child["available"]:
            return "not-exposed",None
    values=[]
    for row in path:
        value=row["limits"].get(controller)
        if value is None:
            return "unknown-limit",None
        if value!="max":
            values.append(value)
    return "upper-bound", min(values) if values else "max"

def delta(before,after):
    if before[:5]!=after[:5]:
        return "incompatible",None
    first,last=before[5:],after[5:]
    if first[0]>=last[0]:
        return "bad-order",None
    if last[1]<first[1]:
        return "counter-regressed",None
    return "delta",last[1]-first[1]

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    data=fixture()
    for name,args in data["limits"].items():
        print(name,*effective(data,*args))
    for name,rows in data["pairs"].items():
        print(name,*delta(*rows))
