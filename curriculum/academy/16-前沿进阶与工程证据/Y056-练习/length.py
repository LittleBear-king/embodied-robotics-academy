from itertools import product

VALUES=("x","y")
EOS="E"
PAD="P"

def frames(seq,termination,max_records):
    if termination!="eos":
        return None
    n=0
    ended=False
    for token in seq:
        if ended:
            if token!=PAD:return None
        elif token==EOS:
            if n==0 or n%2:return None
            ended=True
        elif token in VALUES:
            n+=1
            if n>2*max_records:return None
        else:return None
    return n//2 if ended else None

def oracle(maxlen,max_records):
    language={}
    for r in range(1,max_records+1):
        for prefix in product(VALUES,repeat=2*r):
            for pads in range(max(0,maxlen-2*r)):
                language[prefix+(EOS,)+(PAD,)*pads]=r
    return language

def prefix_count(ready, valid, cap):
    n=0
    for deadline,ok in zip(ready[:cap],valid[:cap]):
        if deadline<=0 or not ok:break
        n+=1
    return n

def prefix_witness(ready,valid,cap):
    return max(k for k in range(cap+1) if all(x>0 and y for x,y in zip(ready[:k],valid[:k])))

def require(ok,reason):
    if not ok:raise SystemExit(reason)

def main():
    require(frames(tuple("xyxxEP"),"eos",3)==2,"two complete records")
    require(frames(tuple("xyxE"),"eos",3) is None,"midrecord eos")
    require(frames(tuple("xyxx"),"budget",3) is None,"no natural completion")
    require(frames(tuple("xyE"),"forced",3) is None,"forced is not ordinary")
    require(frames(tuple("xyEPx"),"eos",3) is None,"payload after end")
    require(prefix_count((3,0,5),(True,True,True),3)==1,"cannot skip expired")
    n=0
    for max_records in range(1,4):
        grammar=oracle(7,max_records)
        for length in range(8):
            for seq in product(("x","y","E","P","?"),repeat=length):
                for stop in ("eos","budget","forced"):
                    require(frames(seq,stop,max_records)==(grammar.get(seq) if stop=="eos" else None),"grammar enumeration")
                    n+=1
    m=0
    for ready in product(range(-1,2),repeat=4):
        for valid in product((False,True),repeat=4):
            for cap in range(5):
                require(prefix_count(ready,valid,cap)==prefix_witness(ready,valid,cap),"prefix witness")
                m+=1
    print("six symbols -> two records; midrecord, cap, forced, trailing payload -> rejected")
    print("valid prefix 1 with expired middle; later entry not promoted")
    print("independent grammar and prefix checks",n,m)
if __name__=="__main__":
    main()
