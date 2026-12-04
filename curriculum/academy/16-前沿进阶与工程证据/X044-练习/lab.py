import argparse
from fractions import Fraction as F
import json
from pathlib import Path

COUNTS={"AL":6,"AR":2,"BL":4,"BR":6}
N=8

def evaluate(overrides):
    rows={}
    valid={}
    for cell,preset in COUNTS.items():
        actual,result=overrides.get(cell,(cell,preset))
        reason="valid"
        if actual is None or result is None:
            reason="missing"
        elif cell[0]!=actual[0]:
            reason="wrong_category"
        elif cell[1]!=actual[1]:
            reason="wrong_position"
        if reason=="valid":
            valid[cell]=result
        rows[cell]=dict(actual=actual,seen_count=result,reason=reason,
                        rate=str(F(result,N)) if reason=="valid" else None)
    total=sum(valid.values())
    missing=len(COUNTS)-len(valid)
    return dict(rows=rows,observed_rate=str(F(total,N*len(valid))),
                plan_band=[str(F(total,N*len(COUNTS))),str(F(total+N*missing,N*len(COUNTS)))],
                qualified=len(valid))

def means(cells):
    return str(F(sum(COUNTS[c] for c in cells),N*len(cells)))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    dest=p.parse_args().new_dir
    al,ar,bl,br=(F(n,N) for n in COUNTS.values())
    report=dict(
      cases=dict(full=evaluate({}),missing_br=evaluate({"BR":(None,None)}),
                 wrong_position=evaluate({"BR":("BL",6)}),
                 wrong_category=evaluate({"BR":("AR",6)})),
      contrasts=dict(position_A=str(ar-al),position_B=str(br-bl),
                     category_L=str(bl-al),category_R=str(br-ar),
                     interaction=str((br-bl)-(ar-al)),
                     history_like=means(("AL","BR")),crossed=means(("AR","BL")),
                     mean_A=means(("AL","AR")),mean_B=means(("BL","BR")),
                     mean_L=means(("AL","BL")),mean_R=means(("AR","BR"))))
    dest.mkdir()
    (dest/"report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
