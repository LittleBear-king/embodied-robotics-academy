"""Independent paper witness for one qualified event bracket and one widened bracket."""
import json
import sys
from pathlib import Path

keys=("onset","send_to_motor","effective_to_motor","motor_to_load","motor_to_arrival")
def out(why,*xs):
    return dict(reason=why,**dict(zip(keys,[s.split() if s is not None else None for s in xs])))
def no(why):
    return out(why,*[None]*5)
base=out("eligible","7 9","6 9","3 6","1 4","4 7")
rows=dict(good=base,early_glitch=base,uncertain_sample=out("eligible","5 9","4 9","1 6","1 6","4 9"),
          overlap=out("eligible","7 9","6 9","-3 1","1 4","4 7"),
          no_load=out("eligible","7 9","6 9","3 6",None,"4 7"),
          right_censored=no("bracket_or_hold_missing"),left_censored=no("bracket_or_hold_missing"),
          wrong_event=no("command_unbound"),wrong_clock=no("timebase_unbound"),
          processed_republication=no("witness_not_independent"))
want=dict(rows=rows,shared_offset=["3","6"],separate_offset=["-1","10"],
          same_screen_delta_witness=dict(apparent="6",offset="2",conditional_actual="4"))
if json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))!=want:
    raise SystemExit("Z029 independent clock/event witness mismatch")
print("Z029 hand check: ten event cards, shared-clock witness and separate-clock counterexample")
