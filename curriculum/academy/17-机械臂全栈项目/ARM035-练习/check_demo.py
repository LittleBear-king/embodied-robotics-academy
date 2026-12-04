import argparse
import itertools
import json
from fractions import Fraction as F
from pathlib import Path


def check(ok,why):
    if not ok: raise SystemExit(why)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path)
    r=json.loads(p.parse_args().report.read_text())
    refs={
      "ideal":["CONDITIONAL_GRAVITY_FRICTION","5","2"],
      "order":["CONDITIONAL_GRAVITY_FRICTION","5","2"],
      "known_asymmetry":["EVEN_ODD_ONLY","6","2"],
      "unknown_bias":["EVEN_ODD_ONLY","6","2"],
      "wrong_pose":["CONTEXT_MISMATCH",None,None],"wrong_load":["CONTEXT_MISMATCH",None,None],
      "speed":["UNMATCHED_SPEED",None,None],"zero":["UNMATCHED_SPEED",None,None],
      "acc":["NONZERO_ACCELERATION",None,None],
      "two_speeds":["AFFINE_ODD_MODEL","2","1"],"one_speed":["UNDERDETERMINED",None,None],
      "conflict":["CONFLICTING_SPEED",None,None],"holdout_fails":["MODEL_MISMATCH",None,None],
    }
    check(r["cards"]==refs,"manual cards")
    grid={(a,b,c,d):(pairs,fit) for a,b,c,d,pairs,fit in r["grid"]}
    keys=set(itertools.product(range(-2,3),range(3),range(3),(-1,0,1)))
    check(len(r["grid"])==len(keys)==135 and set(grid)==keys,"grid")
    for (g,c,k,b),(pairs,fit) in grid.items():
        check(len(pairs)==3 and fit==["AFFINE_ODD_MODEL",str(c),str(k)],"inverse basis")
        for u,(label,e,o) in zip((1,2,4),pairs):
            a,d=F(e),F(o)
            check(a+d==g+b+c+k*u and a-d==g+b-c-k*u,"reconstruction")
            check(label==("EVEN_ODD_ONLY" if b else "CONDITIONAL_GRAVITY_FRICTION"),"bias scope")
    check(r["evidence"]=="SYNTHETIC_ONLY" and r["hardware"]=="NOT_RUN" and
          r["real_friction"]=="NOT_IDENTIFIED" and r["current_as_torque"]=="NOT_ASSUMED","scope")
    print("ARM035: 13 paper cards, 135 identified-model grids, synthetic only")
