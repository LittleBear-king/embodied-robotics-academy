"""Independent paper witness for two accepted steady strata versus broader NOT accepted."""
import json
import sys
from pathlib import Path

def no(reason):
    return dict(reason=reason,prediction=None,residual=None,position=None,
                onset=None,energy_balance=None,energy=None)
def yes(y,r,p,o=None,b=None,e=None):
    return dict(reason="eligible",prediction=y,residual=r.split(),position=p,
                onset=o,energy_balance=b,energy=e)
rows=dict(
 steady_pos=yes("4","-1/4 1/4","inside"),
 steady_neg=yes("-4","-1/2 0","inside"),
 reversal=yes("2","-2 -3/2","outside","overlap","0","consistent"),
 warmth=yes("2","-1/2 5/4","overlap"),
 wrong_clock=no("timing_unqualified"),
 training_alias=no("holdout_unqualified"),
 wrong_axis=no("axis_unqualified"),
 frozen_change=no("version_unqualified"),
 rebound_no_reference=no("reference_unqualified"),
 energy_counterexample=yes("0","0 0","inside",None,"1","inconsistent"))
# Position can fail although the separate passivity balance is exactly met.
# Broad requested scope is a conjunction; it cannot borrow the steady-only verdict.
a=dict(model="Frozen2-paper-v1",fit_rows=[[1,2],[2,4]],rows=rows,
       steady_only=dict(decision="synthetic_only_supported",failures=[],gaps=[]),
       broad=dict(decision="not_supported",failures=["reversal.position"],
                  gaps=["reversal.onset","warmth.position","disturbance.position"]))
if json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))!=a:
    raise SystemExit("Z030 independent verdict table mismatch")
print("Z030 hand-check: 10 records, two different use-scope verdicts")
