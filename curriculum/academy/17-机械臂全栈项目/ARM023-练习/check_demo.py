import argparse
import itertools
import json
from pathlib import Path


def check(ok,reason):
    if not ok: raise SystemExit(reason)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path)
    r=json.loads(p.parse_args().report.read_text())
    cards={
        "a_plus":[[0,-1],"COLUMN"],"a_minus":[[0,-1],"COLUMN"],
        "b_plus":[[1,0],"COLUMN"],"b_minus":[[1,0],"COLUMN"],
        "no_move":[None,"NO_OBSERVABLE_DELTA"],"coupled":[None,"NOT_ONE_JOINT"],
        "half":[None,"HALF_TURN_AMBIGUOUS"],"bad_basis":[None,"INVALID_WITNESS"],
        "epoch":[None,"WRONG_EPOCH"],"wrap_unknown":[None,"NO_SHORT_STEP_PROOF"],
        "no_raw_step":[None,"NO_RAW_SINGLE_DELTA"],"rotated":[[0,-1],"COLUMN"],
    }
    check(r["cards"]==cards and r["matrix"]==[[0,1],[-1,0]],"paper matrix mismatch")
    # Quarter-turn labels form a cyclic group; no vector products required.
    # Each grid displacement is known from its constructed integer offsets.
    phases={0:0,1:1,3:-1}
    expected={(k,l,a,b):([None,"HALF_TURN_AMBIGUOUS"] if 2 in (a,b)
                         else [[phases[a],phases[b]],"OK"])
              for k,l,a,b in itertools.product(range(4),repeat=4)}
    table={(k,l,a,b):[sign,mode] for k,l,a,b,sign,mode in r["grid"]}
    check(len(r["grid"])==len(expected)==256 and table==expected,"grid phase mismatch")
    check(r["hardware"]=="NOT_RUN" and r["evidence"]=="SYNTHETIC_ONLY"
          and all(r[k]=="NOT_IDENTIFIED" for k in ("zero_offset","scale","torque")),"scope mismatch")
    print("ARM023: 12 synthetic cards, 256 phase cells, sign only")
