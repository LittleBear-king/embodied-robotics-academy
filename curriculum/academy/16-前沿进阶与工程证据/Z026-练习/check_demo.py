"""Independent fixed quarter-turn witness; no import from the generator."""
import json
import sys
from pathlib import Path

def yes(p,r):
    return dict(status="eligible",fit=["1","3","-2"],phase_step="1/4",
                period_steps=p,time_law_8_absolute=r)
def no(why):
    return dict(status=why,fit=None,phase_step=None,period_steps=None,time_law_8_absolute=None)
# Mean 1; phase 0 is 1+3, 1/4 is 1-2. At fast tick 2 the
# time-period-8 hypothesis compares its second phase (-1) to actual -2.
a=dict(rows=dict(slow=yes(8,[0,0,0,0]),fast=yes(4,[0,None,1,None]),
                 wrong_anchor=no("anchor_unbound"),epoch_change=no("epoch_unbound"),
                 unpaired_reference=no("reference_unbound"),missing_bin=no("coverage_unqualified")),
       alias=dict(sampled_quarter=dict(k1=list(range(4)),k5=list(range(4))),
                  eighth_grid_witness=dict(index=1,k1=1,k5=5)),
       rotate_report=["1","-2","-3"],
       stagnant=dict(all_phase_zero=[0,0,0,0],identifiable=["offset_plus_cosine"],
                     unavailable=["sine","separate_offset","separate_cosine"]))
if json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))!=a:
    raise SystemExit("Z026 independent phase contrast mismatch")
print("Z026 hand-check: 2 aligned, 4 deferred, rotation and alias witnesses")
