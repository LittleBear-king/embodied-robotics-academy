from fractions import Fraction as F
from itertools import product

def cost(payload):
    if type(payload) is not int or not 0<=payload<=1500:
        raise ValueError("modeled untagged MAC client data range")
    frame=max(64,18+payload)
    return frame,frame+8,frame+20

def mix(lengths, rate):
    costs=[cost(p) for p in lengths]
    busy=sum(c[2] for c in costs)*8
    return F(rate*len(lengths),busy),F(rate*sum(lengths)*8,busy)

def take(lengths,slots,tail):
    return next((i for i in range(len(lengths),-1,-1)
                 if sum(cost(n)[2] for n in lengths[:i])-(12 if i and not tail else 0)<=slots),0)

def eq(a,b):
    if a!=b:
        raise AssertionError((a,b))

def main():
    cases=[
        (cost(0),(64,72,84)),
        (cost(45),(64,72,84)),
        (cost(46),(64,72,84)),
        (cost(47),(65,73,85)),
        (cost(1500),(1518,1526,1538)),
        (mix([46],100_000_000),(F(100_000_000,672),F(100_000_000*46,84))),
        (mix([1500],100_000_000),(F(100_000_000,12304),F(100_000_000*1500,1538))),
        (mix([46,1500],100_000_000),(F(200_000_000,12976),F(100_000_000*1546,1622))),
        (take([46,46],168,True),2),
        (take([46,46],167,True),1),
        (take([46,46],156,False),2),
        (take([46,46],155,False),1),
    ]
    for a,b in cases:
        eq(a,b)
    n=0
    for x,y,w,tail in product((0,1,45,46,47,128,1500),(0,1,45,46,47,128,1500),range(170),(False,True)):
        slot=0
        ends=[]
        for p in (x,y):
            for k in (7,1,6,6,2,p,len(range(p,46)),4):
                for _ in range(k):
                    slot+=1
            ends.append(slot+(12 if tail else 0))
            for _ in range(12):
                slot+=1
        eq(take([x,y],w,tail),sum(t<=w for t in ends))
        n+=1
    print(f"SYNTHETIC ONLY PASS: 12 fixed checks; {n} independent slot-walk contrasts")
    print("46/1500 modeled data octets: steady costs 84/1538 byte-times; 2 minimum frames: 156 or 168 byte-times by endpoint")

if __name__=="__main__":
    main()
