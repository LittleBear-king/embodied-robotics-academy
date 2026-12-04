"""Synthetic domain matrix; does not reset, read or modify any device."""
from itertools import product

Y,N,U="yes","no","unknown"
KEYS=("power-envelope","reset-preserves","init-preserves","schema","observation")
DOMAINS=("ordinary","auxiliary","archive")

# Invented examples, explicitly not taken from any real MCU.
TABLE={
    "narrow":((Y,Y,N,Y,N),(Y,Y,Y,Y,Y),(Y,Y,Y,Y,Y)),
    "wide":((N,N,U,Y,U),(Y,N,Y,Y,U),(Y,Y,Y,N,Y)),
    "missing":((U,U,U,Y,U),(U,Y,Y,Y,Y),(Y,Y,Y,Y,U)),
    "archive-only":((N,U,U,Y,U),(N,U,U,Y,U),(Y,Y,Y,Y,Y)),
}

def classify(row):
    no=tuple(k for k,v in zip(KEYS,row) if v==N)
    pending=tuple(k for k,v in zip(KEYS,row) if v==U)
    return ("blocked" if no else "unresolved" if pending else "covered", no, pending)

def independent(row):
    choices=dict(zip(KEYS,({True} if v==Y else {False} if v==N else {True,False} for v in row)))
    aggregate={all(values) for values in product(*(choices[k] for k in KEYS))}
    summary={frozenset({True}):"covered",frozenset({False}):"blocked",
             frozenset({True,False}):"unresolved"}[frozenset(aggregate)]
    return (summary,tuple(k for k in KEYS if choices[k]=={False}),
            tuple(k for k in KEYS if len(choices[k])==2))

def need(ok,item):
    if not ok:
        raise RuntimeError(item)

def main():
    anchors=(
        ((Y,Y,Y,Y,Y),("covered",(),())),
        ((Y,Y,N,Y,Y),("blocked",("init-preserves",),())),
        ((U,Y,Y,Y,Y),("unresolved",(),("power-envelope",))),
        ((U,Y,Y,N,Y),("blocked",("schema",),("power-envelope",))),
        ((Y,Y,Y,Y,U),("unresolved",(),("observation",))),
        ((Y,N,Y,Y,Y),("blocked",("reset-preserves",),())),
        ((N,N,N,N,N),("blocked",KEYS,())),
    )
    for row,ans in anchors:
        need(classify(row)==independent(row)==ans,("anchor",row))
    grids=0
    for row in product((Y,N,U),repeat=len(KEYS)):
        need(classify(row)==independent(row),("grid",row))
        grids+=1
    print(f"anchors={len(anchors)} cells={grids} hardware=not-run")
    for title,rows in TABLE.items():
        print(title,tuple((label,classify(row)[0]) for label,row in zip(DOMAINS,rows)))

if __name__ == "__main__":
    main()
