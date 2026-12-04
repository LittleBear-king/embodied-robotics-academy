from itertools import product

def budget(rows, capacity, initial=0):
    if not 0 <= initial <= capacity:
        raise ValueError("inventory")
    q=initial
    rejected=0
    peak=q
    for demand, service in rows:
        accepted=min(capacity-q,demand)
        rejected+=demand-accepted
        q+=accepted
        peak=max(peak,q)
        q=max(0,q-service)
    return peak,rejected,q

def review(boundary, time_upper, time_cap, cpu_upper, cpu_cap,
           inventory, expected, saved, sealed):
    if boundary is False:
        return "BLOCK"
    if (time_upper is not None and time_upper > time_cap or
        cpu_upper is not None and cpu_upper > cpu_cap or
        inventory is not None and inventory[1] > 0 or
        saved is not None and saved < expected):
        return "BLOCK"
    if boundary is None or time_upper is None or cpu_upper is None or inventory is None or saved is None or not sealed or inventory[2] != 0:
        return "UNPROVEN"
    return "WITHIN_SYNTHETIC_SCOPE"

def eq(a,b):
    if a!=b:
        raise AssertionError((a,b))

def main():
    rows=((2,0),(2,1),(0,0),(1,2),(0,2))
    clean=budget(rows,4)
    small=budget(rows,3)
    eq(clean,(4,0,0))
    eq(small,(3,1,0))
    base=(True,3,3,4,4,clean,5,5,True)
    tests={0:(None,"UNPROVEN",False,"BLOCK"),
           1:(None,"UNPROVEN",4,"BLOCK"),
           3:(None,"UNPROVEN",5,"BLOCK"),
           5:(None,"UNPROVEN",small,"BLOCK"),
           7:(None,"UNPROVEN",4,"BLOCK"),
           8:(False,"UNPROVEN",True,"WITHIN_SYNTHETIC_SCOPE")}
    eq(review(*base),"WITHIN_SYNTHETIC_SCOPE")
    for i,(x,y,u,v) in tests.items():
        for val,want in ((x,y),(u,v)):
            args=list(base)
            args[i]=val
            eq(review(*args),want)
    eq(review(*base[:5],(4,0,1),5,5,True),"UNPROVEN")
    eq(review(None,None,3,5,4,None,5,None,False),"BLOCK")
    n=0
    for cap,start in ((k,s) for k in range(5) for s in range(k+1)):
        for raw in product(range(3),repeat=6):
            seq=list(zip(raw[::2],raw[1::2]))
            box=[0]*start
            lost=[]
            sizes=[len(box)]
            for a,b in seq:
                for _ in range(a):
                    if len(box)==cap:
                        lost.append(1)
                    else:
                        box.append(1)
                sizes.append(len(box))
                for _ in range(min(b,len(box))):
                    box.pop(0)
            eq(budget(seq,cap,start),(max(sizes),len(lost),len(box)))
            n+=1
    print(f"SYNTHETIC ONLY PASS: 17 fixed checks; {n} independent queue contrasts")
    print("Same 5 arrival labels / 4 slots peak 4 lost 0 / 3 slots peak 3 lost 1; both finish empty")

if __name__=="__main__":
    main()
