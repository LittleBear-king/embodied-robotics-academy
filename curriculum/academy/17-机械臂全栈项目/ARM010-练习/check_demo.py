"""Independent expected requirement cards and truth-table enumeration."""
import json
from itertools import product
from pathlib import Path
import sys

def status(state,reason,**other):
    return dict(state=state,reason=reason,**other)

OK=status("PAPER_ELIGIBLE","ORDINARY",exception_used=False,hardware="NOT_RUN")
EX=status("PAPER_ELIGIBLE","REPORT_ONLY_EXCEPTION",exception_used=True,hardware="NOT_RUN")
STOP=status("PAPER_STOP","HARD_DEVIATION")
HOLD=status("HOLD_EVIDENCE","UNPROVEN_OBSERVATION")
REC=status("HOLD_RECOVERY","SEPARATE_REVIEW_UNPROVEN")
LATE=status("REWORK_REPORT","VALID_OPTIONAL_EXCEPTION_MISSING")
E={
 "normal_edge":OK,"hard_breach":STOP,"hazard_over_exception":status("PAPER_STOP","EVENT_REPORTED"),
 "hard_over_exception":STOP,"hard_over_malformed_report":STOP,"unproven_event":HOLD,
 "other_fixture":status("HOLD_EVIDENCE","WRONG_CONTEXT"),"mark_missing":HOLD,
 "report_late":LATE,"report_exception_ok":EX,"exception_past_limit":LATE,
 "exception_expired":LATE,"exception_other_case":LATE,
 "stop_no_recovery":REC,"stop_stale_recovery":REC,"stop_recovered_on_paper":OK,
 "improper_numeric":status("HOLD_EVIDENCE","INPUT_CONTRACT"),
}

def verify(p):
    actual=json.loads(p.read_text(encoding="utf-8"))
    observed=actual.pop("grid")
    if actual!=dict(contract="ARM010-paper-v1",hardware="NOT_RUN",cases=E):
        raise ValueError("manual requirement matrix")
    n=0
    expected=[]
    for d,w,e in product(range(5),range(7),(False,True)):
        nominal=all((d<=2,w<=3))
        exception=all((d<=2,3<w<=5,e))
        blocked=any((d>2,w>5,(w>3 and not e)))
        if (nominal or exception)==blocked or (nominal and exception):
            raise ValueError("independent numeric region partition")
        expected.append("PAPER_ELIGIBLE" if not blocked else ("PAPER_STOP" if d>2 else "REWORK_REPORT"))
        n+=1
    if observed!=expected:
        raise ValueError("computed and hand numeric partitions differ")
    print(f"ARM010 PASS: 17 paper cards; {n} hand-partition cells; hardware NOT_RUN")

if __name__=="__main__":
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/"demo/report.json")
