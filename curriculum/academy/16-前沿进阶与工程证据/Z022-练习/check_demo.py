"""Independent fixed numerical table, derived from per-unit teaching budgets."""
import json
import sys
from pathlib import Path

p=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
cols=("motor_speed","motor_torque","p_input","p_output","loss")
def yes(values, limits=()):
    return dict(status="limited" if limits else "within",limits=list(limits),**dict(zip(cols,values.split())))
def no(why):
    return dict(status=why,limits=[],**dict.fromkeys(cols))
rows=dict(G3=yes("6 16/3 32 24 8",("motor_torque",)),
          G4=yes("8 4 32 24 8"),
          G5=yes("10 16/5 32 24 8"),
          G6=yes("12 8/3 32 24 8",("gear_speed",)),
          impossible_power=yes("10 4 40 30 10",("motor_power","gear_load_power")),
          mirrored=yes("-8 -4 32 24 8"),
          negative_motion=yes("-8 -4 32 24 8"),
          recoverable_paper=yes("8 -3/2 24 12 12"),
          reverse_power=yes("8 -15/8 30 15 15",("motor_power","gear_load_power")),
          stopped=no("zero_power_efficiency_undefined"),unpaired=no("unpaired_ports"),
          unknown_storage=no("unknown_storage"),wrong_flow=no("unqualified_flow"),wrong_eta=no("invalid_contract"))
if p!=dict(rows=rows,interval=dict(g_min="4",g_max="5",integer_candidates=[4,5])):
    raise SystemExit("Z022 independent budget witness mismatch")
print("Z022 hand-check: fourteen cards and two qualifying paper ratios")
