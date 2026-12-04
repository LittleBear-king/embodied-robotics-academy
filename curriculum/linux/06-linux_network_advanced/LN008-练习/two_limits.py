from fractions import Fraction as F
from itertools import product

def count(cap_octets, cap_items, work):
    used = done = 0
    for size in work:
        if done == cap_items or used + size > cap_octets:
            break
        used += size
        done += 1
    return done, used

def ledger(cap_octets,cap_items,size,n,ms):
    done,used=count(cap_octets,cap_items,(size,)*n)
    return done,used,F(1000*done,ms),F(8000*used,ms)

def eq(x,y):
    if x!=y:
        raise AssertionError((x,y))

def main():
    eq(ledger(6000,30,60,100,100), (30,1800,300,144000))
    eq(ledger(6000,30,600,10,100), (10,6000,100,480000))
    eq(ledger(6000,30,60,20,100), (20,1200,200,96000))
    eq(ledger(6000,30,600,20,100), (10,6000,100,480000))
    eq(ledger(6000,30,200,30,100), (30,6000,300,480000))
    eq(ledger(5999,30,200,30,100), (29,5800,290,464000))
    eq(ledger(6000,29,200,30,100), (29,5800,290,464000))
    eq(count(7,3,(6,2,1)), (1,6))
    eq(count(7,3,(2,1,6)), (2,3))
    eq(count(9,0,(1,)), (0,0))
    eq(count(0,9,(1,)), (0,0))
    eq(count(10,5,()), (0,0))
    n=0
    for cap,items,work in product(range(13),range(6),product(range(1,5),repeat=4)):
        feasible = {}
        for i in range(len(work)+1):
            prefix=work[:i]
            slots=[None for size in prefix for _ in range(size)]
            if len(prefix)<=items and len(slots)<=cap:
                feasible[i]=len(slots)
        i=max(feasible)
        eq(count(cap,items,work),(i,feasible[i]))
        n+=1
    print(f"SYNTHETIC ONLY PASS: 12 fixed checks; {n} independent prefix-slot contrasts")
    print("Equal demand 6000 octets: small 30/100, large 10/10. Equal demand 20 items: small 20, large 10.")

if __name__=="__main__":
    main()
