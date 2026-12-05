"""Independent arithmetic from hand energy ledger; no generator import."""
import json
import sys
from pathlib import Path

def h(x,s,e,a,r):
    return dict(core=x,shell=s,energy=e,transfer_out=a,mechanical_proxy=r)
base=h("0","0","0",None,"1")
early1=h("2","0","4","0","7")
both=h("1","1/2","4","0","4")
early3=h("3/4","1/2","7/2","1/2","13/4")
still=h("0","0","0","0","1")
def yes(*hist):
    return dict(reason="eligible",history=list(hist))
def no(reason):
    return dict(reason=reason,history=None)
rows=dict(early=yes(base,early1,both,early3),late=yes(base,still,early1,both),
          equilibrium=yes(h("4","2","16",None,"13"),h("4","2","16","2","13")),
          ambient_step=yes(base,h("0","1","4","-4","1"),h("1/2","3/2","7","-3","5/2")),
          cold_twin=yes(base,still),warm_twin=yes(h("2","0","4",None,"7"),both),
          shell_only_ambiguous=no("core_initial_unknown"),ambient_unpaired=no("ambient_unpaired"),
          invalid_heat_source=no("heat_boundary_unqualified"),late_measurement=no("measurement_unpaired"),
          wrong_role=no("holdout_role_unqualified"))
ans=dict(rows=rows,interval_model=[[["0","2"],["0","0"]],[["0","1"],["0","1/2"]],[["0","3/4"],["0","1/2"]]])
if json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))!=ans:
    raise SystemExit("Z027 independent thermal energy ledger mismatch")
print("Z027 hand check: pulse order, equal-shell twins, equilibrium, sign, and five deferrals")
