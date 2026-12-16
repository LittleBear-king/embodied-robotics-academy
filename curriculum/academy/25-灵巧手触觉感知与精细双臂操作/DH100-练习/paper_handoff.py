"""DH100: purely offline, invented library puzzle handoff."""
from dataclasses import dataclass
from itertools import product, combinations

@dataclass(frozen=True)
class Claim:
    key: str
    book: str
    version: int

@dataclass(frozen=True)
class Evidence:
    eid: str
    key: str
    book: str
    version: int
    kind: str
    valid: bool=True
    shared: bool=True
    target: str=""

def check(v,m):
    if not v:
        raise ValueError(m)

def key(e):
    return e.key,e.book,e.version

def ckey(c):
    return c.key,c.book,c.version

def rowwise(claims, es, scope):
    states={}
    index=set()
    execute=set()
    for c in claims:
        local=[e for e in es if e.valid and key(e)==ckey(c)]
        base={e.eid:e for e in local if e.kind=="source"}
        pairs=[(base[e.target],e) for e in local
               if e.kind=="replay" and e.target in base]
        rejected=any(e.kind=="reject" for e in local)
        state="rejected" if rejected else "replay" if pairs else "source" if base else "pending"
        states[c.key]=state
        if not rejected and (c.book,c.version) in scope:
            if any(e.shared for e in base.values()):
                index.add(c.key)
            if any(a.shared and b.shared for a,b in pairs):
                execute.add(c.key)
    return states,index,execute

def setwise(claims,es,scope):
    known={ckey(c) for c in claims}
    active={e for e in es if e.valid and key(e) in known}
    sources={e for e in active if e.kind=="source"}
    replay={e for e in active if e.kind=="replay"}
    joins={(s,r) for s in sources for r in replay if key(s)==key(r) and s.eid==r.target}
    universe={c.key for c in claims}
    a={s.key for s in sources}
    r={s.key for s,_ in joins}
    d={e.key for e in active if e.kind=="reject"}
    parts=(("rejected",d),("replay",r-d),("source",a-(r|d)),("pending",universe-(a|d)))
    check(all(not first&second for (_,first),(_,second) in combinations(parts,2)),"overlap")
    check(set().union(*(p for _,p in parts))==universe,"loss")
    allowed={c.key for c in claims if (c.book,c.version) in scope}-d
    return ({name:state for state,part in parts for name in part},
            {s.key for s in sources if s.shared}&allowed,
            {s.key for s,p in joins if s.shared and p.shared}&allowed)

def verify(claims, es, scope):
    check(len({c.key for c in claims})==len(claims),"duplicate claim")
    check(len({e.eid for e in es})==len(es),"duplicate evidence")
    a=rowwise(claims,es,scope)
    check(a==setwise(claims,es,scope),"row versus set mismatch")
    return a

def item(i,c,kind,**kw):
    return Evidence(i,c.key,c.book,c.version,kind,**kw)

def main():
    a,b=(Claim("A","box-a",2),Claim("B","box-b",2))
    scope={("box-a",2)}
    sa=item("sa",a,"source")
    ra=item("ra",a,"replay",target="sa")
    sb=item("sb",b,"source")
    rb=item("rb",b,"replay",target="sb")
    old=Evidence("old","A","box-a",1,"reject")
    direct=item("no",a,"reject")
    check(verify((a,b),(sa,ra,sb,rb,old),scope)==
          ({"A":"replay","B":"replay"},{"A"},{"A"}),"out of scope is not pending")
    check(verify((a,),(sa,),scope)==({"A":"source"},{"A"},set()),"index only")
    check(verify((a,),(ra,),scope)==({"A":"pending"},set(),set()),"orphan")
    check(verify((a,),(sa,item("rx",a,"replay",target="other")),scope)[0]["A"]=="source",
          "incorrect reverse pointer")
    check(verify((a,),(sa,ra,direct),scope)==({"A":"rejected"},set(),set()),"conflict")
    check(verify((a,),(sa,item("ra",a,"replay",target="sa",shared=False)),scope)==
          ({"A":"replay"},{"A"},set()),"core and package are different")
    check(verify((a,),(old,),scope)[0]["A"]=="pending","wrong version")
    check(verify((a,b),(rb,sb,ra,sa),scope)==
          verify((a,b),(sa,ra,sb,rb),scope),"order")
    opts=(sa,ra,sb,rb,old,direct,item("x",a,"source",valid=False),
          item("rr",a,"replay",target="sb"),item("b-no",b,"reject",valid=False))
    count=0
    for subset in product((False,True),repeat=len(opts)):
        es=tuple(e for on,e in zip(subset,opts) if on)
        for req in (set(),scope,{("box-b",2)},scope|{("box-b",2)}):
            verify((a,b),es,req)
            count+=1
    print(f"paper-only ledgers={count} named=8")
    print("replay/source/pending/rejected: independent handoff scope and pointer checks")

if __name__=="__main__":
    main()
