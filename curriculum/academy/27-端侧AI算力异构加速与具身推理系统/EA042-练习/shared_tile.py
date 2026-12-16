from itertools import product

ASSIGN = {"plain": (1,3), "same": (1,3), "blank": (0,0)}
REQS = (("viewer","plain","normal","xy",1),
        ("index","plain","normal","xy",1),
        ("viewer","plain","normal","yx",1),
        ("index","plain","normal","xy",1),
        ("viewer","plain","normal","xy",1),
        ("index","plain","normal","xy",2),
        ("viewer","same","normal","xy",2),
        ("index","same","invert","xy",2))


def need(test, label):
    if not test:
        raise ValueError(label)


def card(req):
    who,name,style,layout,rev=req
    need(who in ("viewer","index"), "role")
    need(name in ASSIGN and style in ("normal","invert")
         and layout in ("xy","yx") and rev in (1,2), "domain")
    return ASSIGN[name],style,layout,rev


def encode(key):
    vals,style,layout,rev=key
    cells=vals if layout=="xy" else vals[::-1]
    return tuple(rev+x if style=="normal" else rev-x for x in cells)


def run(requests, cached):
    prev=None
    value=()
    ledger=[]
    for req in requests:
        key=card(req)
        hit=cached and key==prev
        if not hit:
            value=encode(key)
        ledger.append((value,hit))
        prev=key
    return ledger


def independent(req):
    _,name,style,layout,rev=req
    a,b=ASSIGN[name]
    s=1 if style=="normal" else -1
    return (rev+s*a,rev+s*b) if layout=="xy" else (rev+s*b,rev+s*a)


def main():
    a=run(REQS,True)
    b=run(REQS,False)
    need([v for v,_ in a]==[independent(r) for r in REQS]==[v for v,_ in b],"answers")
    need(tuple(i+1 for i,(_,hit) in enumerate(a) if hit)==(2,5,7),"hand hits")
    print("requests",len(REQS),"encodes_plain",len(b),"encodes_shared",sum(not h for _,h in a))
    for i,(v,hit) in enumerate(a,1):
        print(i,*v,"hit" if hit else "miss")
    picks=REQS[:3]+(REQS[5],)
    for rs in product(picks,repeat=4):
        out=run(rs,True)
        need([v for v,h in out]==[independent(r) for r in rs],"oracle")
        need(tuple(h for v,h in out)==(False,)+tuple(card(x)==card(y) for x,y in zip(rs,rs[1:])),"one slot")
    z=(("viewer","blank","normal","xy",1),("index","blank","normal","yx",1))
    out=run(z,True)
    need(out[0][0]==out[1][0] and not out[1][1],"equal output not same key")
    for req, reason in ((("stale","plain","normal","xy",1),"role"),
                        (("viewer","plain","normal","xy",3),"domain")):
        try:
            card(req)
        except ValueError as exc:
            need(str(exc)==reason,"wrong reason")
        else:
            raise ValueError("bad request accepted")
    print("256 traces; 8 hand rows; 3 controls")


if __name__=="__main__":
    main()
