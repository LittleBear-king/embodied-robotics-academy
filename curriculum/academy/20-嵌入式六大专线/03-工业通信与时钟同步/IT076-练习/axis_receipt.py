from fractions import Fraction as Q
from itertools import product

# Each affine mapping is output-axis turns per synthetic native count.
M = {("paper-A","target"): (7,100,Q(1,120),-20,220),
     ("paper-A","sample"): (7,30,Q(1,96),-66,126),
     ("paper-B","target"): (7,-50,Q(-1,80),-130,30),
     ("paper-B","sample"): (7,20,Q(1,160),-140,180)}
EPS = Q(1,40)


def read(row, origin, role, epoch):
    source, layer, gen, raw = row
    if (source,layer,gen)!=(origin,role,epoch) or (source,layer) not in M:
        return None
    registered, zero, gain, lo, hi = M[source,layer]
    if gen != registered or type(raw) is not int or not lo <= raw <= hi:
        return None
    return (raw-zero)*gain


def encode(origin, request):
    _,zero,gain,lo,hi = M[origin,"target"]
    native = zero+request/gain
    if native.denominator != 1 or not lo <= native <= hi:
        return None
    return native.numerator


def audit(origin, epoch, request, candidate, observed):
    sent = read(candidate,origin,"target",epoch)
    actual = read(observed,origin,"sample",epoch)
    tx = None if sent is None else sent-request
    rx = None if actual is None else actual-request
    gate = ("DISAGREE" if (tx is not None and tx != 0) or
            (rx is not None and abs(rx) > EPS) else
            "UNPROVEN" if tx is None or rx is None else "MATCH")
    return tx,rx,gate


def main():
    a="paper-A"
    b="paper-B"
    x=Q(1,4)
    goal=(b,"target",7,-70)
    sample=(b,"sample",7,60)
    def go(g=goal,s=sample):
        return audit(b,7,x,g,s)
    cases = [
        (encode(a,x),130), (encode(b,x),-70),
        (encode(a,-x),70), (encode(b,-x),-30),
        (encode(a,Q(1,192)),None), (encode(b,Q(2)),None),
        (encode(a,Q(1)),220), (encode(b,Q(-1)),30),
        (go(),(0,0,"MATCH")),
        (go(s=(b,"sample",7,64)),(0,EPS,"MATCH")),
        (go(s=(b,"sample",7,65)),(0,Q(1,32),"DISAGREE")),
        (go(s=(b,"sample",7,56)),(0,-EPS,"MATCH")),
        (go(s=(b,"sample",7,55)),(0,Q(-1,32),"DISAGREE")),
        (go((b,"target",7,-30)),(Q(-1,2),0,"DISAGREE")),
        (go(s=(b,"target",7,-70)),(0,None,"UNPROVEN")),
        (go(s=(b,"sample",6,60)),(0,None,"UNPROVEN")),
        (go(s=(a,"sample",7,54)),(0,None,"UNPROVEN")),
        (go(s=(b,"sample",7,181)),(0,None,"UNPROVEN")),
        (go(g=(b,"target",7,-131)),(None,0,"UNPROVEN")),
        (audit(a,7,x,(a,"target",7,130),(a,"sample",7,54)),(0,0,"MATCH")),
        (audit(a,7,-x,(a,"target",7,70),(a,"sample",7,6)),(0,0,"MATCH")),
        (go(s=(b,"sample",7,60.0)),(0,None,"UNPROVEN")),
    ]
    for i,(got,want) in enumerate(cases,1):
        if got!=want:
            raise AssertionError((i,got,want))

    grid=0
    for j,d,delta in product(range(-8,9),(a,b),range(-15,16)):
        request=Q(j,8)
        if d==a:
            target,mid,native_bound,base=100+15*j,30+12*j,96,30
        else:
            target,mid,native_bound,base=-50-10*j,20+20*j,160,20
        actual=mid+delta
        err=Q(delta,native_bound) if abs(actual-base)<=native_bound else None
        wanted=(0,err,"UNPROVEN" if err is None else
                "MATCH" if 40*abs(delta)<=native_bound else "DISAGREE")
        found=audit(d,7,request,(d,"target",7,target),(d,"sample",7,actual))
        if encode(d,request)!=target or found!=wanted:
            raise AssertionError((j,d,delta,found,wanted))
        grid+=1
    print("SYNTHETIC ONLY: paper-axis receipts, no hardware, clocks, network or frames")
    print(f"PASS: {len(cases)} fixed cases; {grid} independent rational contrasts")


if __name__ == "__main__":
    main()
