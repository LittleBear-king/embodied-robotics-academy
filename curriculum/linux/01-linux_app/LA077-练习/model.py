import json
from collections import deque
from pathlib import Path

def word(s):
    return isinstance(s,str) and bool(s) and all(c in "abcdefghijklmnopqrstuvwxyz-0123456789" for c in s)

def review(root,objects,stock,paths):
    if (root not in objects or not all(word(k) and isinstance(v,list) and all(map(word,v)) and len(v)==len(set(v)) for k,v in objects.items())
        or not all(word(k) and all(word(n) and t in objects for n,t in v.items()) for k,v in stock.items())
        or not all(k in objects and isinstance(v,list) and all(x in stock for x in v) and len(v)==len(set(v)) for k,v in paths.items())):
        raise ValueError("teaching contract")
    seen={root}
    todo=deque([root])
    edges=[]
    while todo:
        owner=todo.popleft()
        order=paths.get(owner,[])
        for need in objects[owner]:
            result=next(((group,stock[group][need]) for group in order if need in stock[group]),None)
            edges.append((owner,need,result))
            if result and result[1] not in seen:
                seen.add(result[1])
                todo.append(result[1])
    return ("missing" if any(r is None for _,_,r in edges) else "candidates",edges)

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    f=fixture()
    for label,paths in f.pop("modes").items():
        print(label,review(**f,paths=paths))
