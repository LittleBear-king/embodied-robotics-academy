"""SYNTHETIC ONLY: base-ten tokens, not a protocol checksum implementation."""
from collections import Counter
from itertools import product

TX = (("a","c0",(2,4),"device"),("b","c0",(7,5),"software"),
      ("c","c1",(9,1),"device"),("d","c1",(6,8),"unobserved"))
RX = (("u","c0",(2,4),4,"verified"),("v","c0",(7,5),8,"software"),
      ("w","c1",(9,1),1,"software"),("z","c1",(6,8),None,"unknown"))
IRQ = (("c0",1),("c1",1))


def check(got,want):
    if got != want:
        raise AssertionError((got,want))


def seal(tokens):
    return (-sum(tokens)) % 10


def wheel(tokens, mark):
    cursor=0
    for n in (*tokens,mark):
        for _ in range(n):
            cursor=0 if cursor==9 else cursor+1
    return cursor==0


def tx_record(name,cpu,tokens,actor):
    if actor=="unobserved":
        return name,cpu,"PENDING",None,"UNKNOWN"
    value=seal(tokens)
    return name,cpu,"PENDING" if actor=="device" else "SOFTWARE_READY",value,actor


def rx_record(name,cpu,tokens,mark,witness):
    if witness=="verified":
        return name,cpu,"ACCEPT_WITNESS",False
    if witness=="software" and mark is not None:
        return name,cpu,"ACCEPT_SOFTWARE" if seal(tokens)==mark else "REJECT_SOFTWARE",True
    return name,cpu,"UNKNOWN",False


def main():
    tx,rx=tuple(tx_record(*r) for r in TX),tuple(rx_record(*r) for r in RX)
    tx_cpu=Counter(row[1] for row in tx if row[-1]=="software")
    rx_cpu=Counter(row[1] for row in rx if row[-1])
    fixed=[
        (tx[0],("a","c0","PENDING",4,"device")),
        (tx[1],("b","c0","SOFTWARE_READY",8,"software")),
        (tx[2],("c","c1","PENDING",0,"device")),
        (tx[3],("d","c1","PENDING",None,"UNKNOWN")),
        (rx[0][-2:],("ACCEPT_WITNESS",False)), (rx[1][-2:],("ACCEPT_SOFTWARE",True)),
        (rx[2][-2:],("REJECT_SOFTWARE",True)), (rx[3][-2:],("UNKNOWN",False)),
        (tx_cpu,{"c0":1}), (rx_cpu,{"c0":1,"c1":1}),
        (wheel((2,4),4),True), (wheel((1,5),4),True),
        (wheel((2,4),5),False),
        (rx_record("a","c0",(1,2),0,"unknown")[-2:],("UNKNOWN",False)),
    ]
    for got,want in fixed:
        check(got,want)
    n=0
    for x,y,a in product(range(10),repeat=3):
        check(seal((x,y))==a,wheel((x,y),a))
        n+=1
    check(n,1000)
    print("SYNTHETIC ONLY: irq", dict(IRQ))
    print("Tx pre and result:", tx)
    print("Rx outcomes:", rx)
    print("CPU software finalization Tx / validation Rx:",dict(tx_cpu),dict(rx_cpu))
    print(f"{len(fixed)} fixed + {n} independent checksum wheel contrasts passed")


if __name__=="__main__":
    main()
