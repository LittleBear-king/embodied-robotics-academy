"""A separate answer key, deriving from hand contrasts and eighth units."""
import json
import sys
from fractions import Fraction as F
from pathlib import Path

def require(flag,why):
    if not flag:
        raise SystemExit(why)

p=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
# Low/high sums at each time: 4 and 8; change of group means: 2 in 2.
# High/low gaps: 6 and 6 over a span of four; their second difference is zero.
require(p["coeff"] == list(map(str,(2,1,F(3,2),0))),"contrasts")
require(p["warmup_twins"] == [[s,s] for s in ("-1","3","7")],"alias witness")
require(p["threshold"]=="1/2","threshold")
def okay(status,a,b):
    # Residual numerators when all outputs are expressed in quarters.
    return dict(status=status,static_residual=str(F(a,4)),state_residual=str(F(b,4)),
                static_exceeds=abs(a)>2,state_exceeds=abs(b)>2)
def no(status):
    return dict(status=status, static_residual=None,state_residual=None,
                static_exceeds=None,state_exceeds=None)
stable="stable_check"
challenge="frozen_model_challenge"
expected=dict(same_batch=okay(stable,0,0),late_high=okay(stable,0,0),
              history_cold=okay(challenge,-15,0),history_hot=okay(challenge,9,0),
              wrong_channel=no("unknown_temperature_channel"),
              no_reference=no("unknown_reference"),
              out_of_domain=no("outside_rectangle"),
              no_history=no("unknown_initial_thermal_state"),
              stable_unwitnessed=no("unwitnessed_stable_cell"),
              boundary_control=okay(stable,2,2))
require(p["records"]==expected,"cards")
require(set(p)=={"coeff","warmup_twins","records","threshold"},"top level")
print("Z018 independent hand-contrast check: 10 cards")
