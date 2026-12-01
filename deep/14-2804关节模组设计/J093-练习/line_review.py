"""J093 synthetic line evidence, no hardware, production or device messages."""
import json
from pathlib import Path


def assess(r):
    if set(r)!={"mark","fixture","before_tick","plus_tick","minus_tick","after_tick","structure_record"}:
        raise ValueError("wrong paper record")
    ticks=[r[k] for k in ("before_tick","plus_tick","minus_tick","after_tick")]
    if any(x is not None and type(x) is not int for x in ticks):
        raise ValueError("counts must be exact synthetic integers")
    before,plus,minus,after=ticks
    if any(x is None for x in ticks):
        pos=neg=drift=mid_delta_doubled=None
        zero,sign="missing_ticks","missing_ticks"
    else:
        pos,neg,drift=plus-before,minus-before,after-before
        mid_delta_doubled=plus+minus-2*before
        zero=("paper_zero_stable" if abs(drift)<=3 and abs(mid_delta_doubled)<=4 else "paper_zero_mismatch")
        sign=("paper_direction_matches" if 95<=pos<=105 and -105<=neg<=-95 else "paper_direction_or_span_mismatch")
    record=r["structure_record"]
    if record not in ("independent_paper_match","paper_mismatch","unknown"):
        raise ValueError("unknown paper structural status")
    identity=(r["fixture"],r["mark"])==("paper-fixture-r2","paper-datum-A")
    accepted=identity and zero=="paper_zero_stable" and sign=="paper_direction_matches" and record=="independent_paper_match"
    return {"identity_matched":identity,"zero":zero,"direction":sign,"structure":record,
            "positive_span_tick":pos,"negative_span_tick":neg,"neutral_drift_tick":drift,
            "twice_midpoint_offset_tick":mid_delta_doubled,"paper_suite_matches":accepted,
            "physical_fixture_qualified":False,"line_release":False}


if __name__=="__main__":
    x=json.loads(Path(__file__).with_name("observations.json").read_text())
    for case,row in x.items():
        print(case,json.dumps(assess(row),sort_keys=True,ensure_ascii=False))
