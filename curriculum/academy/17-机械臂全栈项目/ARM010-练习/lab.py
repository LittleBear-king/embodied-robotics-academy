"""Fictional requirements review; not safety control, no device or runtime hooks."""
import argparse
import json
from itertools import product
from pathlib import Path

BASE=dict(case="T7",contract="desk-paper-v1",fixture="fixture-r2",
          hazard=False,independent_mark=True,error=2,report_slots=3,day=4,
          exception=None,pending_stop=None,recovery=None)
EX=dict(case="T7",contract="desk-paper-v1",fixture="fixture-r2",
        target="REPORT_WAIT",expires=6,authorized=True)
REC=dict(id="paper-stop-2",independent_review=True,clear_witness=True)

def audit(z):
    def s(state,reason,**other):
        return dict(state=state,reason=reason,**other)
    if z["hazard"] is True:
        return s("PAPER_STOP","EVENT_REPORTED")
    if (z["contract"],z["fixture"])!=("desk-paper-v1","fixture-r2"):
        return s("HOLD_EVIDENCE","WRONG_CONTEXT")
    if z["hazard"] is not False or z["independent_mark"] is not True:
        return s("HOLD_EVIDENCE","UNPROVEN_OBSERVATION")
    err,wait,day=z["error"],z["report_slots"],z["day"]
    if type(err) is not int or err<0:
        return s("HOLD_EVIDENCE","INPUT_CONTRACT")
    if err>2:
        return s("PAPER_STOP","HARD_DEVIATION")
    if z["pending_stop"] is not None:
        r=z["recovery"]
        if not (isinstance(r,dict) and r.get("id")==z["pending_stop"] and
                r.get("independent_review") is True and r.get("clear_witness") is True):
            return s("HOLD_RECOVERY","SEPARATE_REVIEW_UNPROVEN")
    if any(type(i) is not int or i<0 for i in (wait,day)):
        return s("HOLD_EVIDENCE","INPUT_CONTRACT")
    if wait<=3:
        return s("PAPER_ELIGIBLE","ORDINARY",exception_used=False,hardware="NOT_RUN")
    ex=z["exception"]
    if not (isinstance(ex,dict) and all(ex.get(k)==z[k] for k in ("case","contract","fixture")) and
            ex.get("target")=="REPORT_WAIT" and ex.get("authorized") is True and
            type(ex.get("expires")) is int and day<ex["expires"] and wait<=5):
        return s("REWORK_REPORT","VALID_OPTIONAL_EXCEPTION_MISSING")
    return s("PAPER_ELIGIBLE","REPORT_ONLY_EXCEPTION",exception_used=True,hardware="NOT_RUN")

def report():
    def card(**changes):
        return audit(dict(BASE,**changes))
    grid=[card(error=d,report_slots=w,exception=EX if e else None)["state"]
          for d,w,e in product(range(5),range(7),(False,True))]
    return dict(contract="ARM010-paper-v1",hardware="NOT_RUN",grid=grid,cases={
        "normal_edge":card(),
        "hard_breach":card(error=3),
        "hazard_over_exception":card(hazard=True,report_slots=4,exception=EX),
        "hard_over_exception":card(error=3,report_slots=4,exception=EX),
        "hard_over_malformed_report":card(error=3,report_slots=None),
        "unproven_event":card(hazard=None,report_slots=4,exception=EX),
        "other_fixture":card(fixture="fixture-r1"),
        "mark_missing":card(independent_mark=None,error=0),
        "report_late":card(report_slots=4),
        "report_exception_ok":card(report_slots=5,exception=EX),
        "exception_past_limit":card(report_slots=6,exception=EX),
        "exception_expired":card(report_slots=4,exception=EX,day=6),
        "exception_other_case":card(report_slots=4,exception=dict(EX,case="T8")),
        "stop_no_recovery":card(pending_stop="paper-stop-2"),
        "stop_stale_recovery":card(pending_stop="paper-stop-3",recovery=REC),
        "stop_recovered_on_paper":card(pending_stop="paper-stop-2",recovery=REC),
        "improper_numeric":card(error=False),
    })

if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("--new-dir",type=Path,required=True)
    out=a.parse_args().new_dir
    out.mkdir()
    (out/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",encoding="utf-8")
