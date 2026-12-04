"""SYNTHETIC ONLY: fixed paper credits and defensive admission accounting."""
from itertools import product

# releases, ordinary offers, reserved-class offer
PLAN=((0,4,0),(0,0,1),(2,0,0),(0,2,0),(0,0,1),(4,0,0))


def check(got,want):
    if got!=want: raise AssertionError((got,want))


def gate(total, cap, reserve, used, ordinary, special):
    free=total-used
    room=cap-used
    own=min(ordinary,max(free-reserve,0),room)
    one=min(special,free-own,room-own)
    return used+own+one,own,one,ordinary-own,special-one


def oracle(total,cap,reserve,used,ordinary,special):
    credits=set(range(total))
    available=credits-set(range(used))
    seats=list(range(used,cap))
    good=[0,0]
    for kind,n in enumerate((ordinary,special)):
        for _ in range(n):
            if not seats or len(available)<=(reserve if kind==0 else 0):
                break
            available.remove(min(available))
            seats.pop()
            good[kind]+=1
    return total-len(available),*good,ordinary-good[0],special-good[1]


def run(reserve,total=4,cap=4):
    used=0
    rows=[]
    for t,(ask_release,a,b) in enumerate(PLAN):
        released=min(ask_release,used)
        used-=released
        reset=used
        nxt,x,y,d,e=gate(total,cap,reserve,used,a,b)
        check((nxt,x,y,d,e),oracle(total,cap,reserve,used,a,b))
        used=nxt
        rows.append((t,released,reset,a,b,x,y,d,e,used,total-used))
    fields=tuple(sum(r[i] for r in rows) for i in (1,5,6,7,8))
    check(sum(fields[1:3]),fields[0]+used)
    return rows,fields


def main():
    a,ast=run(0)
    b,bst=run(1)
    fixed=[
        (ast,(6,6,0,0,2)),(bst,(6,4,2,2,0)),
        (a[1][5:],(0,0,0,1,4,0)),(b[1][5:],(0,1,0,0,4,0)),
        (b[0][5:],(3,0,1,0,3,1)),(b[2][1:3],(2,2)),
        (gate(5,2,0,2,1,1),(2,0,0,1,1)),
        (gate(2,2,2,0,3,1),(1,0,1,3,0)),
        (a[-1][-2:],(0,4)),(b[-1][-2:],(0,4)),
    ]
    for got,want in fixed: check(got,want)
    n=0
    for total,cap in product(range(5),repeat=2):
        for r in range(total+1):
            for used,ordinary,special in product(range(min(total,cap)+1),range(4),range(3)):
                check(gate(total,cap,r,used,ordinary,special),
                      oracle(total,cap,r,used,ordinary,special))
                n+=1
    print("SYNTHETIC ONLY: step released after-release offer-ordinary offer-special admitted-ordinary admitted-special denied-ordinary denied-special pending free")
    for name,rows,info in (("shared",a,ast),("reserved",b,bst)):
        print(name,*rows,sep="\n")
        print("released ordinary special denied-ordinary denied-special",info)
    print(f"{len(fixed)} fixed + {n} independent slot contrasts passed")


if __name__=="__main__":
    main()
