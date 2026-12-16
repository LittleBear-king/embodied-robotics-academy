from itertools import product

T = (("t1",1,3),("t2",2,5),("t4",4,6))
V = (("v2",2,2),("v4",4,5),("v6",6,7))
HEADER=2


def need(ok,label):
    if not ok:
        raise ValueError(label)


def pairs(limit):
    need(type(limit) is int and limit>=0,"bad capacity")
    return [(t[0],v[0],HEADER+t[1]+v[1],t[2]+v[2])
            for t,v in product(T,V) if HEADER+t[1]+v[1]<=limit]


def choose(limit):
    feasible=pairs(limit)
    return min(feasible,key=lambda a:(-a[3],a[2],a[0],a[1])) if feasible else None


def independent(limit):
    found=None
    for slots in range(limit+1):
        for label,n,u in T:
            for kind,m,w in V:
                if HEADER+n+m==slots:
                    candidate=(label,kind,slots,u+w)
                    if found is None or candidate[3]>found[3] or (
                         candidate[3]==found[3] and (slots,label,kind)<(found[2],found[0],found[1])):
                        found=candidate
    return found


def validate(t,v,paid,limit):
    a=next((x for x in T if x[0]==t),None)
    b=next((x for x in V if x[0]==v),None)
    need(a is not None and b is not None,"unknown block")
    need(HEADER+a[1]+b[1]==paid,"wrong bill")
    need(paid<=limit,"over cap")
    return True


def main():
    expected={4: None,5:("t1","v2",5,5), 7:("t1","v4",7,8),8:("t2","v4",8,10),
              9:("t2","v4",8,10),10:("t2","v6",10,12),12:("t4","v6",12,13)}
    for limit,want in expected.items():
        got=choose(limit)
        need(got==want,"hand row")
        print(limit,got)
    for cap in range(33):
        got=choose(cap)
        need(got==independent(cap),"independent enumeration")
        if got is not None:
            need(validate(*got[:3],cap),"check chosen")
    cases=(("t3","v4",9,9,"unknown block"),("t2","v4",6,9,"wrong bill"),
           ("t4","v6",12,11,"over cap"))
    for a,b,n,budget,label in cases:
        try:
            validate(a,b,n,budget)
        except ValueError as exc:
            need(str(exc)==label,"wrong reason")
        else:
            raise ValueError("invalid bill accepted")
    need(len(pairs(9))==6 and choose(6)==("t2","v2",6,7),"boundary")
    print("33 capacities; 7 hand rows; 4 controls")


if __name__ == "__main__":
    main()
