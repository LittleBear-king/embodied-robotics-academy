import json
from pathlib import Path

def verify(scope, inventory, requested, after, again):
    declared = {}
    for ident, owner, role, mark in inventory:
        if not all(isinstance(s, str) and s for s in (ident, owner, mark)) or role not in ("temporary", "protected") or ident in declared:
            raise ValueError("invalid inventory")
        declared[ident] = (owner, role, mark)
    if not scope or not declared or len(set(requested)) != len(requested) or not set(requested) <= set(declared):
        raise ValueError("invalid receipt")
    want = {x for x,(owner,role,_) in declared.items() if owner == scope and role == "temporary"}
    def view(rows):
        out = {}
        for i,s,m in rows:
            if i not in declared or i in out or s not in ("present","pending","absent") or not (m is None if s == "absent" else isinstance(m,str) and m):
                raise ValueError("invalid observation")
            out[i] = (s,m)
        return out
    a,b = map(view,(after,again))
    result = {}
    absent = ("absent", None)
    for i,(_,_,mark) in sorted(declared.items()):
        x,y = a.get(i),b.get(i)
        states = (x,y)
        if i in want:
            if (x == absent and y not in (None,absent)) or any(v and v != absent and v[1] != mark for v in states):
                status = "identity-drift"
            elif None in states:
                status = "missing"
            elif x == y == absent:
                status = "stable-absent"
            elif y == absent:
                status = "late-completion"
            else:
                status = "unresolved"
        elif any(v and v != ("present",mark) for v in states):
            status = "retention-violation"
        else:
            status = "missing" if None in states else "stable-retained"
        result[i] = status
    codes = set(result.values())
    out,unrequested = sorted(set(requested)-want),sorted(want-set(requested))
    verdict = ("reject" if out or codes & {"retention-violation","identity-drift"} else
               "hold" if unrequested or codes & {"missing","late-completion","unresolved"} else "accept")
    return {"verdict":verdict,"objects":result,"out":out,"unrequested":unrequested}

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    f = fixture()
    print(json.dumps(verify(**f)))
    print(json.dumps(verify(**dict(f, after=f["again"]))))
