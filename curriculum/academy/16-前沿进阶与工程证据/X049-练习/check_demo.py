import json
import sys
from pathlib import Path

def partial(h):
    return dict(reasons=dict(E=dict(status="eligible",numerator=80,planned=100),H=h),
                observed_conditional="4/5",equal_band=["2/5","9/10"],
                raw_plan_band=["8/11","9/11"],equal_difference_A_minus_B=["-7/20","3/20"])

want=dict(raw="29/110 81/110 -26/55".split(),
          layer={"E":"9/10 4/5 1/10".split(),"H":"1/5 1/10 1/10".split()},
          common={
              "0":"1/5 1/10 1/10".split(),"1/4":"3/8 11/40 1/10".split(),
              "1/2":"11/20 9/20 1/10".split(),"3/4":"29/40 5/8 1/10".split(),
              "1":"9/10 4/5 1/10".split()},
          decomposition={"same_target":"1/10","different_mix":"-63/110"},
          partial_missing=partial(dict(status="missing",numerator=None,planned=10)),
          partial_mismatch=partial(dict(status="different_definition",numerator=1,planned=10)))
if json.loads(Path(sys.argv[1]).read_bytes())!=want:
    raise SystemExit("independent mixture/decomposition/missing-support table mismatch")
print("raw reversal, five common mixes and separated partial evidence verified")
