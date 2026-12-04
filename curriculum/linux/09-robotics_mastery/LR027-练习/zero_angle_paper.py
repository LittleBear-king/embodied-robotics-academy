"""LR027: Verify synthetic joint zero with independent forward generation."""
from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import product
from math import ceil, floor
import json

N=32
A="paper-A"
NARROW=F(1,4)
WIDE=F(1,2)


def require(ok,why):
    if not ok:
        raise ValueError(why)


def infer(raw,z,sign,cap,version=A):
    if version!=A:
        return "unknown_version",[]
    if sign not in (-1,1):
        return "unknown_direction",[]
    if type(raw) is not int or not 0<=raw<N:
        return "malformed",[]
    d=raw-z
    lower=ceil(-cap-F(d,N))
    upper=floor(cap-F(d,N))
    candidates=sorted(sign*(F(d,N)+j) for j in range(lower,upper+1))
    return ("contradiction","unique","ambiguous")[min(2,len(candidates))],candidates


def generated(raw,z,sign,cap):
    hits=[]
    for m in range(ceil(-N*cap),floor(N*cap)+1):
        absolute=z+sign*m
        encoded=absolute-N*(absolute//N)
        if encoded==raw:
            hits.append(F(m,N))
    return hits


def infer_direction():
    roles=((29,F(0)),(27,F(1,16)))
    start=roles[0][0]
    winners=[]
    for sig in (-1,1):
        if all(target in infer(code,start,sig,NARROW)[1] for code,target in roles):
            winners.append(sig)
    require(winners==[-1],"direction witness")
    return start,winners[0]


def report():
    z,sign=infer_direction()
    results={str(q):infer(q,z,sign,NARROW) for q in (29,27,31,1,13,21)}
    require(results=={"29":("unique",[F(0)]),"27":("unique",[F(1,16)]),
                     "31":("unique",[F(-1,16)]),"1":("unique",[F(-1,8)]),
                     "13":("contradiction",[]),"21":("unique",[F(1,4)])},"holdout")
    half_turn=infer(13,z,sign,WIDE)
    require(half_turn==("ambiguous",[F(-1,2),F(1,2)]),"branch")
    states=[infer(29,z,sign,NARROW,"paper-B"),infer(29,z,None,NARROW),infer(32,z,sign,NARROW)]
    require([x[0] for x in states]==["unknown_version","unknown_direction","malformed"],
            "reject roles")
    count=0
    for zz,sg,raw,cap in product(range(N),(-1,1),range(N),(NARROW,WIDE)):
        require(generated(raw,zz,sg,cap)==infer(raw,zz,sg,cap)[1],
                ("independent exact witness",zz,sg,raw,cap))
        count+=1
    require(count==4096,"scope")
    fixed_interval=(F(z-28,N),F(z-27,N))
    drift_interval=((F(z)-F(1,4)-28)/N,(F(z)+F(1,4)-27)/N)
    require(fixed_interval==(F(1,32),F(1,16)) and drift_interval==(F(3,128),F(9,128)),
            "quantization envelope")
    average=[infer(q,z,sign,NARROW)[1][0] for q in (28,30)]
    anchored=[n for n in range(N) if all(F(0) in generated(q,n,sign,NARROW)
                                         for q in (28,30))]
    require(average==[F(1,32),F(-1,32)] and not anchored,"two-history cross-check")
    right=F(1,16)
    wrong_count_direct=F(z-1,N)
    require(wrong_count_direct==F(7,8),"wrong raw subtraction")
    require(right-F(1,8)==F(-1,16),"model zero difference")
    return {"zero_code":z,"sign":sign,"states":results,"half_turn":half_turn,
            "invalid":states,"sweep":count,"quantized_fixed":fixed_interval,
            "quantized_uncertain":drift_interval,"quantized_boundaries":"left_open_right_closed",
            "zero_history_mean_residuals":average,"zero_history_shared_candidates":anchored,
            "wrong_wrapped_subtraction":wrong_count_direct}


def main():
    p=ArgumentParser()
    p.add_argument("--report",required=True,action="store_true")
    p.parse_args()
    print(json.dumps(report(),default=str,sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main()
