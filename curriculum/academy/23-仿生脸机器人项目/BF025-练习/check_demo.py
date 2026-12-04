"""Independent fixed truth-table and source ledger checker; no generator imports."""
import csv
import sys
from collections import Counter
from pathlib import Path

BASE_A=("chalk-neck","2","1","2","3","observation","fixture-v1","1")
BASE_B=("chalk-face","2","1","2","3","observation","fixture-v1","0")

def changed(c, **fields):
    names=("axis","epoch","sequence","sample","visible","role","mapping","position")
    return tuple(fields.get(k,v) for k,v in zip(names,c))

N2=changed(BASE_A,sequence="2",sample="6",visible="7")
F2=changed(BASE_B,sequence="2",sample="6",visible="7")
PROOF={
 "normal":[BASE_A,BASE_B,N2,F2], "silent":[],
 "after-timeout":[changed(c,sample="8",visible="9") for c in (N2,F2)],
 "partial":[BASE_A,N2], "echo":[BASE_A,changed(BASE_B,role="echo")],
 "old":[BASE_A,changed(BASE_B,epoch="1")],
 "wrong-mapping":[BASE_A,changed(BASE_B,mapping="obsolete")],
 "duplicate":[BASE_A,BASE_B,BASE_B],
 "conflict":[BASE_A,BASE_B,changed(BASE_B,visible="5",position="1")],
 "future-dated":[BASE_A,changed(BASE_B,sample="4")],
 "reordered":[N2,F2,BASE_A,BASE_B,changed(BASE_B,sequence="0",visible="7")],
 "late-old":[BASE_A,BASE_B,changed(F2,epoch="1")],
 "out-of-band":[BASE_A,changed(BASE_B,position="4")],
 "update-old":[BASE_A,BASE_B,changed(F2,sample="1")],
}
AXES=dict(normal="FF FF FF FF",silent="MM MM MM MM",
          partial="FM FM FM FM",echo="FM FM SM SM",old="FM FM SM SM",
          duplicate="FF FF SS SS",conflict="FF FC SC SC",reordered="FF FF FF FF")
AXES.update({"after-timeout":"MM MM MM FF","wrong-mapping":"FM FM SM SM",
             "future-dated":"FM FM SM SM","late-old":"FF FF SS SS",
             "out-of-band":"FO FO SO SO","update-old":"FF FF SR SR"})
STATES=dict(normal="RRRR",silent="WWTT",partial="WWTT",echo="WWTT",old="WWTT",
            duplicate="RRTT",conflict="RWTT",reordered="RRRR")
STATES.update({"after-timeout":"WWTT","wrong-mapping":"WWTT","future-dated":"WWTT",
               "late-old":"RRTT","out-of-band":"WWTT","update-old":"RRTT"})
WORDS=dict(F="fresh",M="missing",S="stale",C="conflict",O="outside",R="regressed")
VERDICTS=dict(R="evidence-ready",W="read-only-wait",T="timeout-latched")


def require(ok,label):
    if not ok:
        raise ValueError(label)


def check(path):
    def read(name):
        with (path / (name+".csv")).open(newline="") as f:
            return list(csv.DictReader(f))
    observed=Counter((r["case"],tuple(r[k] for k in (
        "axis","epoch","sequence","sample","visible","role","mapping","position"))) for r in read("claims"))
    require(observed == Counter((case,c) for case,cs in PROOF.items() for c in cs),"claims identity")
    status=read("status")
    expected={(scene,str(tick)):(WORDS[n],WORDS[f],VERDICTS[letter]) for scene in PROOF
              for tick,(n,f),letter in zip((3,5,7,9),AXES[scene].split(),STATES[scene])}
    require(len(status)==56 and {(r["case"],r["tick"]) for r in status}==set(expected),"planned identity")
    for r in status:
        require(r["emitted_actions"]=="0","read-only boundary")
        require(tuple(r[k] for k in ("neck","face","state"))==expected[r["case"],r["tick"]],"startup state")
    return sum(observed.values())


if __name__=="__main__":
    print("Verified BF025: 56 verdicts and",check(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("demo")),"synthetic claims; no actions.")
