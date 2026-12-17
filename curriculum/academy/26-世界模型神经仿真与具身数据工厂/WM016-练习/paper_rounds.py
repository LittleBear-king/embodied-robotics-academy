from itertools import product

TABLES=("A","B")
OPS=(("A",0,"mark"),("A",0,"fail"),("A",0,"done"),("A",1,"reset"),
     ("A",1,"mark"),("A",1,"fail"),("B",0,"fail"),("B",1,"reset"),
     ("B",0,"mark"))

def reducer(events):
    active={t:[0,0,None] for t in TABLES}
    archive=[]
    accepted=set()
    for j,(table,ep,kind) in enumerate(events):
        epoch,count,terminal=active[table]
        if kind=="reset":
            if terminal is not None and ep==epoch+1:
                active[table]=[ep,0,None]
                accepted.add(j)
            continue
        if ep!=epoch or terminal is not None:
            continue
        if kind=="mark":
            active[table][1]+=1
        else:
            active[table][2]=kind
            archive.append((table,epoch,count,kind,j))
        accepted.add(j)
    return tuple(sorted(archive)),tuple((t,*active[t]) for t in TABLES),tuple(sorted(accepted))

def sliced(events):
    archive=[]; live=[]; accepted=[]
    for table in TABLES:
        local=[(j,e,k) for j,(t,e,k) in enumerate(events) if t==table]
        epoch=0
        lower=-1
        while True:
            stops=[(j,k) for j,e,k in local if j>lower and e==epoch and k in ("fail","done")]
            upper,kind=stops[0] if stops else (len(events),None)
            marks=[j for j,e,k in local if lower<j<upper and e==epoch and k=="mark"]
            accepted.extend(marks)
            if kind is None:
                live.append((table,epoch,len(marks),None))
                break
            archive.append((table,epoch,len(marks),kind,upper))
            accepted.append(upper)
            candidates=[j for j,e,k in local if j>upper and e==epoch+1 and k=="reset"]
            if not candidates:
                live.append((table,epoch,len(marks),kind))
                break
            lower=candidates[0]
            accepted.append(lower)
            epoch+=1
    return tuple(sorted(archive)),tuple(live),tuple(sorted(accepted))

def main():
    n=0
    for width in range(6):
        for seq in product(OPS,repeat=width):
            if reducer(seq)!=sliced(seq):
                raise RuntimeError("state routes disagree")
            n+=1
    a,fa,da,ra,nxt,fn,fb,rb,b=OPS
    cases=[
        ((a,fa,ra,nxt), (("A",0,1,"fail",1),), (0,1,2,3)),
        ((fa,ra,a,fn), (("A",0,0,"fail",0),("A",1,0,"fail",3)), (0,1,3)),
        ((ra,a,da), (("A",0,1,"done",2),), (1,2)),
        ((fa,da,ra), (("A",0,0,"fail",0),), (0,2)),
        ((fa,b,ra,fb,rb), (("A",0,0,"fail",0),("B",0,1,"fail",3)), (0,1,2,3,4)),
        ((a,ra,a), (), (0,2)),
        ((nxt,fa,ra), (("A",0,0,"fail",1),), (1,2)),
    ]
    for events,archive,accepted in cases:
        for method in (reducer,sliced):
            result=method(events)
            if result[0]!=archive or result[2]!=accepted:
                raise RuntimeError("named control")
    print(f"ledgers={n} named={len(cases)}")

if __name__ == "__main__":
    main()
