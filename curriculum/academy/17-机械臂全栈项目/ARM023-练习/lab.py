import argparse
import itertools
import json
from pathlib import Path

U=((1,0),(0,1),(-1,0),(0,-1))


def motion(k,l):
    return list(U[k%4]),list(U[(k+l)%4])


def cross(p,q):
    return p[0]*q[1]-p[1]*q[0]


def dot(p,q):
    return sum(a*b for a,b in zip(p,q))


def observe(before,after):
    if any(dot(p,p)!=1 for p in (*before,*after)):
        return None,"INVALID_WITNESS"
    # Dot/cross describe unit rotations as complex pairs.
    d0,c0=dot(before[0],after[0]),cross(before[0],after[0])
    d1,c1=dot(before[1],after[1]),cross(before[1],after[1])
    dr,cr=d1*d0+c1*c0,c1*d0-d1*c0
    if d0 == -1 or dr == -1:
        return None,"HALF_TURN_AMBIGUOUS"
    return [c0,cr],"OK"


def card(raw,before,after,bracket,same=True):
    if not same:
        return None,"WRONG_EPOCH"
    if not bracket:
        return None,"NO_SHORT_STEP_PROOF"
    if raw not in (-1,1):
        return None,"NO_RAW_SINGLE_DELTA"
    outcome,mode=observe(before,after)
    if outcome is None:
        return None,mode
    if not any(outcome):
        return None,"NO_OBSERVABLE_DELTA"
    if all(outcome):
        return None,"NOT_ONE_JOINT"
    return [v*raw for v in outcome],"COLUMN"


def report():
    p=motion(0,0)
    cols=[card(1,p,motion(0,-1),True)[0],card(1,p,motion(1,0),True)[0]]
    return {
        "matrix":[list(row) for row in zip(*cols)],
        "cards":{
          "a_plus":card(1,p,motion(0,-1),True),
          "a_minus":card(-1,p,motion(0,1),True),
          "b_plus":card(1,p,motion(1,0),True),
          "b_minus":card(-1,p,motion(-1,0),True),
          "no_move":card(1,p,p,True),
          "coupled":card(1,p,motion(1,-1),True),
          "half":card(1,p,motion(0,2),True),
          "bad_basis":card(1,p,([1,1],[1,0]),True),
          "epoch":card(1,p,motion(0,-1),True,False),
          "wrap_unknown":card(1,p,motion(0,-1),False),
          "no_raw_step":card(0,p,motion(0,-1),True),
          "rotated":card(1,motion(2,3),motion(2,2),True),
        },
        "grid":[[k,l,r,s,*observe(motion(k,l),motion(k+r,l+s))]
                for k,l,r,s in itertools.product(range(4),repeat=4)],
        "evidence":"SYNTHETIC_ONLY","hardware":"NOT_RUN",
        "zero_offset":"NOT_IDENTIFIED","scale":"NOT_IDENTIFIED","torque":"NOT_IDENTIFIED",
    }


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    args=p.parse_args()
    r=report()
    args.new_dir.mkdir(exist_ok=False)
    (args.new_dir/"report.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    main()
