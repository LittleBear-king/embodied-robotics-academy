import json
from pathlib import Path

def validate(rows, limit):
    for left, right, count in rows:
        if count <= 0 or not (0 <= left < limit and 0 <= right < limit):
            raise ValueError("invalid interval")
        if count > min(limit-left, limit-right):
            raise ValueError("interval outside model")
    for index in (0,1):
        spans = sorted((r[index],r[index]+r[2]) for r in rows)
        if any(a[1] > b[0] for a,b in zip(spans,spans[1:])):
            raise ValueError("overlap")

def translate(rows, value, reverse=False):
    for left,right,count in rows:
        if reverse:
            left,right=right,left
        if left <= value < left+count:
            return right + value-left
    return None

def review(model, path):
    space, kind, destination, value, reverse = path
    limit = model["limit"]
    if kind not in ("uid","gid") or not 0 <= value < limit:
        raise ValueError("invalid input")
    edges = []
    visited = set()
    known = set(model["spaces"]) | {"outer"}
    if space not in known or destination not in known:
        raise ValueError("unknown space")
    while space != destination:
        if space in visited or space not in model["spaces"]:
            raise ValueError("destination is not a recorded ancestor")
        visited.add(space)
        table = model["spaces"][space]
        rows = table[kind]
        validate(rows,limit)
        edges.append((space,table["parent"],rows))
        space = table["parent"]
    if reverse:
        edges.reverse()
    out = [value]
    for child,parent,rows in edges:
        value = translate(rows,value,reverse)
        if value is None:
            return "unmapped:" + child + ":" + parent, tuple(out)
        out.append(value)
    return "translated", tuple(out)

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    data = fixture()
    for name,path in data["queries"].items():
        print(name,*review(data,path))
