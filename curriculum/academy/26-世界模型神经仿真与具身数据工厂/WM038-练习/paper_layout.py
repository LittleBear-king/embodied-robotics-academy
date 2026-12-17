from itertools import product

FIELDS=("edition","mode","width","columns","dtype","shape","values")
ENUMS=(("r1","r2"),("normal","reverse"),(2,3),
       (("id","score"),("score","id")),("integer","token"),(1,2))

def valid(d):
    if set(d)!=set(FIELDS) or any(d[k] not in opts for k,opts in zip(FIELDS,ENUMS)):
        return False
    return (type(d["width"]) is int and type(d["shape"]) is int
            and isinstance(d["values"],tuple)
            and len(d["values"])==d["shape"]
            and all(type(v) is int for v in d["values"]))

def projected(a,b):
    if not valid(a) or not valid(b):
        return "unknown"
    ka=tuple(a[k] for k in FIELDS[:-1])
    kb=tuple(b[k] for k in FIELDS[:-1])
    return "same-layout" if ka==kb else "different-layout"

def compared(a,b):
    if not valid(a) or not valid(b):
        return "unknown"
    if a["edition"]!=b["edition"] or a["mode"]!=b["mode"]:
        return "different-layout"
    if a["width"]!=b["width"] or a["dtype"]!=b["dtype"]:
        return "different-layout"
    if len(a["values"])!=len(b["values"]):
        return "different-layout"
    return "same-layout" if tuple(enumerate(a["columns"]))==tuple(enumerate(b["columns"])) else "different-layout"

def main():
    variants=[]
    for row in product(*ENUMS):
        for v in (0,1):
            variants.append(dict(zip(FIELDS,row+((v,)*row[-1],))))
    for x,y in product(variants,repeat=2):
        if projected(x,y)!=compared(x,y):
            raise RuntimeError("comparison mismatch")
    base=variants[0]
    checks=[
        (dict(base,values=(9,)), "same-layout"),
        (dict(base,values=(9,9),shape=2), "different-layout"),
        (dict(base,values=(9,9)), "unknown"),
        (dict(base,mode="reverse"), "different-layout"),
        (dict(base,columns=("score","id")), "different-layout"),
        (dict(base,edition="r2"), "different-layout"),
        (dict(base,dtype="token"), "different-layout"),
        (dict(base,width=True),"unknown"),
        ({k:v for k,v in base.items() if k!="edition"},"unknown"),
    ]
    for variant,c in checks:
        if projected(base,variant)!=c or compared(base,variant)!=c:
            raise RuntimeError("named case")
    print(f"records={len(variants)} pairs={len(variants)**2} named={len(checks)}")

if __name__=="__main__":
    main()
