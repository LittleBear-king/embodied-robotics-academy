from itertools import product

PRICES={"short":1,"long":3,"panel":2,"note":0}
FIXTURES={
    "exact":(4,("long","short","panel","note"),("admitted","admitted","exhausted","notation")),
    "positive_lack":(2,("long","short","panel","short","short"),
                     ("insufficient","admitted","insufficient","admitted","exhausted")),
    "initial_zero":(0,("note","short","note","long"),("notation","exhausted","notation","exhausted")),
    "change_order":(3,("long","panel","short"),("admitted","exhausted","exhausted")),
    "reverse_order":(3,("panel","short","long"),("admitted","admitted","exhausted")),
}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def audit(limit, rows):
    need(type(limit) is int and limit>=0,"bad limit")
    left=limit
    out=[]
    for key in rows:
        need(key in PRICES,"unknown tag")
        n=PRICES[key]
        if n==0:
            label="notation"
        elif left==0:
            label="exhausted"
        elif n>left:
            label="insufficient"
        else:
            left-=n
            label="admitted"
        out.append((label,left))
    return out


def independent(limit,rows):
    booked=[]
    out=[]
    for key in rows:
        price=PRICES[key]
        total=sum(booked)
        valid=0<price<=limit-total
        label=("admitted" if valid else "notation" if price==0 else
               "insufficient" if total<limit else "exhausted")
        if valid:
            booked.append(price)
        out.append((label,limit-sum(booked)))
    return out


def main():
    for name,(limit,rows,expected) in FIXTURES.items():
        report=audit(limit,rows)
        need(tuple(k for k,v in report)==expected,"hand row")
        print(name,report)
    n=0
    for cap in range(7):
        for seq in product(PRICES,repeat=4):
            actual=audit(cap,seq)
            need(actual==independent(cap,seq),"alternate ledger")
            for (_,a),(_,b) in zip([("start",cap)]+actual,actual):
                need(0<=b<=a<=cap,"conservation")
            n+=1
    for cap, rows, label in ((-1,("short",),"bad limit"),(True,("short",),"bad limit"),
                             (1,("unknown",),"unknown tag")):
        try:
            audit(cap,rows)
        except ValueError as exc:
            need(str(exc)==label,"wrong reason")
        else:
            raise ValueError("bad contract accepted")
    need(audit(2,("panel","note","short"))[-1]==("exhausted",0),"note never adds budget")
    print(f"{n} paper ledgers; 5 hand traces; 4 controls")


if __name__=="__main__":
    main()
