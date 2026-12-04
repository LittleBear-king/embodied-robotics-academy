"""LR025: independent exact synthetic time calibration; no time or network reads."""
from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import product
import json

ANCH0 = (99,101)
ANCH1 = (1100,1102)


def require(ok,why):
    if not ok:
        raise ValueError(why)


def linear_interval(s):
    w=F(s,1000)
    lo=hi=F(0)
    for k,(a,b) in zip((1-w,w),(ANCH0,ANCH1)):
        lo+=min(k*a,k*b)
        hi+=max(k*a,k*b)
    return lo,hi


def witnesses(s):
    # Rebuild complete clocks rather than using the interval-weight expression.
    worlds=[]
    for i,j in product(range(8+1),repeat=2):
        h0,h1=F(99)+F(i,4),F(1100)+F(j,4)
        speed=F(h1-h0,1000)
        worlds.append(h0+speed*s)
    return min(worlds),max(worlds)


def event_record(era,s):
    if era!="epoch-A":
        return "unknown_epoch",None
    if not 0<=s<=1000:
        return "outside_calibration",None
    return "within_calibration",linear_interval(s)


def classify(event,state):
    if event is None or state is None:
        return "unknown"
    a,b=event
    c,d=state
    require(a<=b and c<=d,"bad interval")
    if c<=a and b<=d:
        return "full"
    if max(a,c)<=min(b,d):
        return "possible"
    return "disjoint"


def roundtrip():
    t1,t2,t3,t4=0,13,15,20
    a=t2-t1
    b=t4-t3
    total=(t4-t1)-(t3-t2)
    worlds=[]
    for forward in range(total+1):
        reverse=total-forward
        theta=t2-(t1+forward)
        process=t3-t2
        predicted=(t1,t1+forward+theta,t1+forward+theta+process,
                   t1+forward+process+reverse)
        require(predicted==(t1,t2,t3,t4),"world simulation")
        worlds.append((theta,forward,reverse))
    limits=[min(x[0] for x in worlds),max(x[0] for x in worlds)]
    selected=[x for x in worlds if abs(x[1]-x[2])<=4 and min(x[1:])>=3]
    narrower=[min(x[0] for x in selected),max(x[0] for x in selected)]
    require(limits==[-b,a]==[-5,13] and narrower==[2,6],"time interval")
    require((2,11,7) in worlds and (8,5,13) in worlds,"same records")
    return {"sum":total,"symmetric":F(a-b,2),"bounds":limits,
            "additional_limits":narrower,"example_worlds":[(2,11,7),(8,5,13)]}


def report():
    probe=[F(x,2) for x in range(-200,4201,25)]
    for s in probe:
        require(linear_interval(s)==witnesses(s),"affine witness")
    require(len(probe)==177,"scope")
    h400,h500=linear_interval(400),linear_interval(500)
    right=linear_interval(2000)
    require(h500==(F(1199,2),F(1203,2)),"midpoint")
    require(right==(2099,2105) and event_record("epoch-A",2000)[1] is None,"invalid extrapolation")
    relative=[F(999,10),F(1003,10)]
    envelope=[h500[0]-h400[1],h500[1]-h400[0]]
    require(envelope==[F(981,10),F(1021,10)],"relative bounds")
    near=linear_interval(499)[0],linear_interval(501)[1]
    require(near==(F(598499,1000),F(602501,1000)),"quantized window")
    ranges=[(599,602),(601,604),(602,605),None,(F(1203,2),607)]
    matches=[classify(h500,r) for r in ranges]
    require(matches==["full","possible","disjoint","unknown","possible"],"window modes")
    check=linear_interval(750)
    third=[classify((v,v),check) for v in (851,855)]
    require(third==["full","disjoint"],"held-out event")
    require(event_record("epoch-B",500)==("unknown_epoch",None),"identity")
    return {"affine_checks":len(probe),"mapped_500":h500,
            "counterfactual_2000":right,"formal_2000":event_record("epoch-A",2000),
            "wrong_epoch":event_record("epoch-B",500),"quantized_499_501":near,
            "relative_joint":relative,"relative_naive":envelope,
            "matches":matches,"heldout_750":third,"roundtrip":roundtrip()}


def main():
    parser=ArgumentParser()
    parser.add_argument("--report",required=True,action="store_true")
    parser.parse_args()
    print(json.dumps(report(),sort_keys=True,default=str,separators=(",",":")))


if __name__=="__main__":
    main()
