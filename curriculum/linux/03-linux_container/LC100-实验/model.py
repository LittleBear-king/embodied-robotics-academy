import json
from pathlib import Path

GATES = ("contract","state","resource","startup","recovery","capture","compare","impact","cleanup")

def ints(x, n):
    return len(x) == n and all(type(v) is int and v >= 0 for v in x)

def names(x):
    return all(isinstance(part,list) and all(isinstance(v,str) and v for v in part)
               and len(set(part)) == len(part) for part in x)

def rules(key):
    return {
        "contract": lambda x: x == key[1:3],
        "state": lambda x: x == ["staged","observed"],
        "resource": lambda x: ints(x,2) and x[0] == x[1],
        "startup": lambda x: ints(x,2) and x[0] <= x[1] <= x[0]+2,
        "recovery": lambda x: ints(x,5) and all(a<b for a,b in zip(x,x[1:])),
        "capture": lambda x: ints(x,3) and x[0] <= x[1] < x[2] and x[2]-x[0] <= 3,
        "compare": lambda x: len(x)==4 and x[0]==x[1]=="cold" and ints(x[2:],2) and x[3]-x[2] <= 2,
        "impact": lambda x: len(x)==3 and names(x) and set(x[0]) <= set(x[1]) <= set(x[2]),
        "cleanup": lambda x: x == ["absent","absent","keep","keep"],
    }

def valid_key(key):
    return isinstance(key,list) and len(key)==5 and all(isinstance(x,str) and x for x in key)

def verify(key,rows):
    if not valid_key(key):
        raise ValueError("key")
    table = {}
    for name, observed, seq, payload in rows:
        if name not in GATES or name in table or not valid_key(observed) or type(seq) is not int or seq < 1 or not isinstance(payload,list):
            raise ValueError("receipt")
        table[name] = (observed,seq,payload)
    states = {}
    last = 0
    for gate in GATES:
        if gate not in table:
            states[gate] = "missing"
            continue
        observed,seq,payload = table[gate]
        try:
            ok = rules(key)[gate](payload)
        except (IndexError, TypeError, ValueError):
            ok = False
        states[gate] = ("foreign" if observed != key else
                        "sequence" if seq <= last else "pass" if ok else "negative")
        if seq > last:
            last = seq
    codes = set(states.values())
    return ("reject" if codes & {"foreign","negative","sequence"} else
            "hold" if "missing" in codes else "accept"), states

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    f = fixture()
    rows=f["rows"]
    print("baseline",json.dumps(verify(f["key"],rows)))
    other=rows[-1][:]
    other[1]=f["key"][:4]+["round-1"]
    print("mixed",json.dumps(verify(f["key"],rows[:-1]+[other])))
    print("partial",json.dumps(verify(f["key"],rows[:-1])))
