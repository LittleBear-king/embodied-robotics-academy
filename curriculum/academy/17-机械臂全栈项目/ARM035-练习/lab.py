import argparse
import itertools
import json
from fractions import Fraction as F
from pathlib import Path


def sample(t,v,pose="P",load="L",acc=0):
    return pose,load,acc,v,t


def pair(a,b,odd_known=True,bias_free=True):
    if a[:2]!=b[:2]:
        return ["CONTEXT_MISMATCH",None,None]
    if a[2] or b[2]:
        return ["NONZERO_ACCELERATION",None,None]
    if a[3]==0 or a[3]!=-b[3]:
        return ["UNMATCHED_SPEED",None,None]
    p,n=(a,b) if a[3]>0 else (b,a)
    even,odd=F(p[4]+n[4],2),F(p[4]-n[4],2)
    label="CONDITIONAL_GRAVITY_FRICTION" if odd_known and bias_free else "EVEN_ODD_ONLY"
    return [label,str(even),str(odd)]


def fit(points):
    p=sorted({(u,F(v)) for u,v in points})
    if len({u for u,v in p})!=len(p):
        return ["CONFLICTING_SPEED",None,None]
    if len(p)<2:
        return ["UNDERDETERMINED",None,None]
    (u,f),(v,g)=p[:2]
    slope=(g-f)/(v-u)
    intercept=f-slope*u
    if any(intercept+slope*t!=z for t,z in p):
        return ["MODEL_MISMATCH",None,None]
    return ["AFFINE_ODD_MODEL",str(intercept),str(slope)]


def synthetic(g,c,k,bias):
    pairs=[]
    for u in (1,2,4):
        t=c+k*u
        pairs.append(pair(sample(g+bias+t,u),sample(g+bias-t,-u),bias_free=bias==0))
    return pairs,fit([(u,p[2]) for u,p in zip((1,2,4),pairs)])


def report():
    return {
      "cards":{
          "ideal":pair(sample(7,1),sample(3,-1)),
          "order":pair(sample(3,-1),sample(7,1)),
          "known_asymmetry":pair(sample(8,1),sample(4,-1),odd_known=False),
          "unknown_bias":pair(sample(8,1),sample(4,-1),bias_free=False),
          "wrong_pose":pair(sample(7,1),sample(3,-1,"P2")),
          "wrong_load":pair(sample(7,1),sample(3,-1,load="L2")),
          "speed":pair(sample(7,1),sample(3,-2)),
          "zero":pair(sample(7,0),sample(3,0)),
          "acc":pair(sample(7,1,acc=1),sample(3,-1)),
          "two_speeds":fit([(1,3),(2,4)]),
          "one_speed":fit([(1,3),(1,3)]),
          "conflict":fit([(1,3),(1,4)]),
          "holdout_fails":fit([(1,3),(2,4),(4,8)]),
      },
      "grid":[[g,c,k,b,*synthetic(g,c,k,b)] for g,c,k,b in itertools.product(
          range(-2,3),range(3),range(3),(-1,0,1))],
      "evidence":"SYNTHETIC_ONLY","hardware":"NOT_RUN","scope":"SINGLE_AXIS_PAPER",
      "real_friction":"NOT_IDENTIFIED","current_as_torque":"NOT_ASSUMED"
    }


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    a=p.parse_args()
    result=report()
    a.new_dir.mkdir(exist_ok=False)
    (a.new_dir/"report.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")


if __name__=="__main__":
    main()
