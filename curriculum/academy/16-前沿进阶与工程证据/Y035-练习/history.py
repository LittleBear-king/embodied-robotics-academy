from itertools import product

def decide(rows,now,cut,epoch,life,gap):
    allowed=tuple((t,s) for t,a,e,s in rows if t<=now and a<=cut and e==epoch)
    if not allowed:
        return ("gap" if gap is not None else "no-witness"),None
    last=max(t for t,s in allowed)
    signs={s for t,s in allowed if t==last}
    if gap is not None and gap>=last:
        return "gap",last
    if now-last>life:
        return "expired",last
    if len(signs)>1:
        return "conflict",last
    return next(iter(signs)),last

def oracle(rows,now,cut,epoch,life,gap):
    record=("gap" if gap is not None else "no-witness"),None
    for tick in range(now+1):
        bits=0
        for t,available,e,s in rows:
            if tick==t and e==epoch and available<=cut:
                bits|=1 if s=="E" else 2
        if not bits:
            continue
        if gap is not None and tick<=gap:
            record=("gap",tick)
        elif tick+life<now:
            record=("expired",tick)
        else:
            record=(("E","F","conflict")[bits-1],tick)
    return record

def need(a,b):
    if a!=b:
        raise SystemExit(f"{a!r} != {b!r}")

def main():
    engage=(2,2,1,"E")
    free=(3,3,1,"F")
    late=(3,5,1,"F")
    both=(2,2,1,"F")
    previous=(3,3,0,"F")
    need(decide((),4,4,1,2,None),("no-witness",None))
    need(decide((engage,),4,4,1,2,None),("E",2))
    need(decide((free,engage),4,4,1,2,None),("F",3))
    need(decide((late,engage),4,4,1,2,None),("E",2))
    need(decide((late,engage),4,5,1,2,None),("F",3))
    need(decide((both,engage),4,4,1,2,None),("conflict",2))
    need(decide((previous,engage),4,4,1,2,None),("E",2))
    need(decide((engage,),4,4,1,1,None),("expired",2))
    need(decide((engage,),4,4,1,2,2),("gap",2))
    need(decide((free,engage),4,4,1,2,2),("F",3))
    examples=((1,1,1,"E"),(1,2,1,"F"),engage,free,late,both,previous,(0,0,0,"E"),(4,4,1,"F"))
    cases=0
    for rows in product(examples,repeat=3):
        for now,cut,epoch,life in product((2,3,4),(2,4,5),(0,1),(0,1,2)):
            for gap in (None,0,now):
                args=(rows,now,cut,epoch,life,gap)
                need(decide(*args),oracle(*args))
                cases+=1
    need(cases,118098)
    print("10 anchors; 118098 histories: latest admissible set == independent forward timeline")
    print("same present observation can require E/F; late evidence changes only retrospective view; gap/expiry/conflict retained")

if __name__=="__main__":
    main()
