import hashlib
import json
from itertools import product
from math import prod

POLICY = {"v1": {"I":(1,1),"D":(2,0),"Z":(0,0)},
          "v2": {"I":(1,2),"D":(2,0),"Z":(0,0)}}

def replay(version, start, ops):
    state=start
    rows=[]
    for i,op in enumerate(ops):
        before=state
        if op=="I":
            state+=1 if version=="v1" else 2
        elif op=="D":
            state*=2
        elif op=="Z":
            state=0
        else:
            raise ValueError("unknown token")
        rows.append((i,op,before,state))
    return tuple(rows)

def series(version,start,ops):
    coeff=tuple(POLICY[version][op] for op in ops)
    values=[start]
    for i in range(1,len(coeff)+1):
        pre=coeff[:i]
        value=start*prod(a for a,b in pre)
        value+=sum(b*prod(a for a,_ in pre[j+1:]) for j,(_,b) in enumerate(pre))
        values.append(value)
    return tuple((i,op,values[i],values[i+1]) for i,op in enumerate(ops))

def source(version,start,ops):
    return json.dumps(dict(version=version,start=start,ops=list(ops)),
                      sort_keys=True,separators=(",",":")).encode("ascii")

def pack(version,start,ops):
    data=source(version,start,ops)
    return hashlib.sha256(data).hexdigest(), replay(version,start,ops)

def main():
    n=0
    for version,start,width in product(POLICY,(-1,0,2),range(7)):
        for ops in product("IDZ",repeat=width):
            if replay(version,start,ops)!=series(version,start,ops):
                raise RuntimeError("independent replay mismatch")
            n+=1
    named=[
        ("v1",0,"ID",(1,2)),
        ("v1",0,"DI",(0,1)),
        ("v1",0,"IZ",(1,0)),
        ("v1",0,"DZ",(0,0)),
        ("v2",0,"ID",(2,4)),
        ("v1",2,"ZID",(0,1,2)),
        ("v1",-1,"",()),
    ]
    for version,start,ops,expected in named:
        actual=tuple(row[3] for row in replay(version,start,ops))
        if actual!=expected:
            raise RuntimeError("named case")
    checks=[
        (("v1",0,"IZ"),("v1",0,"DZ")),
        (("v1",0,""),("v2",0,"")),
        (("v1",0,""),("v1",2,"")),
    ]
    for a,b in checks:
        if pack(*a)[0]==pack(*b)[0]:
            raise RuntimeError("manifest identity was omitted")
    print(f"replays={n} named={len(named)+len(checks)}")

if __name__ == "__main__":
    main()
