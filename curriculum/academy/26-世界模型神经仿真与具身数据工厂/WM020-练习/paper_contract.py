from fractions import Fraction
from itertools import product

SHARDS = (("A",), ("B","C","D"))
IDS = tuple(i for group in SHARDS for i in group)
STATES = ("missing","fail","pass")

def procedural(ledger):
    result={}
    invalid=0
    for key,(first,redo) in zip(IDS,ledger):
        if redo!="missing" and first!="fail":
            invalid+=1
        result[key]=(first!="missing", first=="pass" or (first=="fail" and redo=="pass"))
    sizes=tuple(len(g) for g in SHARDS)
    rows=tuple((len(g),sum(result[i][0] for i in g),sum(result[i][1] for i in g)) for g in SHARDS)
    rates=tuple(Fraction(k,n) for n,_,k in rows)
    micro=Fraction(sum(k for _,_,k in rows),sum(sizes))
    macro=sum(rates)/len(rates)
    ok=invalid==0 and all(c==n for n,c,k in rows) and min(rates)>=Fraction(1,2) and micro>=Fraction(3,4)
    return rows,invalid,micro,macro,ok

def set_oracle(ledger):
    scopes=tuple(map(frozenset,SHARDS))
    seen={i for i,(a,b) in zip(IDS,ledger) if a!="missing"}
    first_ok={i for i,(a,b) in zip(IDS,ledger) if a=="pass"}
    first_fail=seen-first_ok
    second_ok={i for i,(a,b) in zip(IDS,ledger) if b=="pass"}
    second_any={i for i,(a,b) in zip(IDS,ledger) if b!="missing"}
    done=first_ok|(first_fail&second_ok)
    invalid=len(second_any-first_fail)
    counts=tuple((len(g),len(g&seen),len(g&done)) for g in scopes)
    micro=Fraction(len(done),len(IDS))
    macro=Fraction(sum(Fraction(len(done&g),len(g)) for g in scopes),len(scopes))
    ok=not invalid and seen==set(IDS) and all(2*len(done&g)>=len(g) for g in scopes) and 4*len(done)>=3*len(IDS)
    return counts,invalid,micro,macro,ok

def main():
    variants=tuple(product(STATES,repeat=2))
    for ledger in product(variants,repeat=len(IDS)):
        if procedural(ledger)!=set_oracle(ledger):
            raise RuntimeError("independent contract mismatch")
    p=("pass","missing")
    f=("fail","missing")
    m=("missing","missing")
    recovered=("fail","pass")
    forbidden=("missing","pass")
    tests=[
        ((p,p,p,p),True), ((p,p,p,f),True), ((p,p,f,f),False),
        ((f,p,p,p),False), ((m,p,p,p),False), ((recovered,p,p,f),True),
        ((forbidden,p,p,p),False), ((("pass","pass"),p,p,p),False),
    ]
    for ledger, want in tests:
        if procedural(ledger)[-1]!=want or set_oracle(ledger)[-1]!=want:
            raise RuntimeError("named case")
    if procedural((p,p,f,f))[2:4] != (Fraction(1,2),Fraction(2,3)):
        raise RuntimeError("macro was confused with micro")
    print("ledgers=6561 named=9")

if __name__ == "__main__":
    main()
