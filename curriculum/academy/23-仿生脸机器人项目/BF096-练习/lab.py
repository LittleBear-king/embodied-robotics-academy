"""Fictional robot-face costing worksheet, exact integer input and rational output."""
import argparse
from collections import Counter
from fractions import Fraction as F
import json
from pathlib import Path

FIELDS=("id","kind","scenario","basis","qty","rate","policy")
CONTRACT={
    "retired":("history","iteration","exclude_future"),
    "fixed":(None,"batch","allocate_once"),
    "unit":(None,"unit","multiply_target"),
    "reserve":(None,"inventory","cash_only")
}

def row(name,kind,scenario,basis,qty,rate,policy):
    return dict(zip(FIELDS,(name,kind,scenario,basis,qty,rate,policy)))

ROWS=(
  row("retired-mold","retired","history","iteration",1,60,"exclude_future"),
  row("retired-tool","retired","history","iteration",2,20,"exclude_future"),
  row("a-kit","fixed","A","batch",1,90,"allocate_once"),
  row("a-mold","fixed","A","batch",1,150,"allocate_once"),
  row("a-drive","unit","A","unit",2,16,"multiply_target"),
  row("a-skin","unit","A","unit",1,24,"multiply_target"),
  row("a-work","unit","A","unit",1,18,"multiply_target"),
  row("a-reserve","reserve","A","inventory",2,16,"cash_only"),
  row("b-kit","fixed","B","batch",1,120,"allocate_once"),
  row("b-drive","unit","B","unit",2,19,"multiply_target"),
  row("b-skin","unit","B","unit",1,32,"multiply_target"),
  row("b-work","unit","B","unit",1,26,"multiply_target"),
  row("b-reserve","reserve","B","inventory",2,19,"cash_only"),
)

def evaluate(rows,n):
    if type(n) is not int or n<1:
        return dict(state="INVALID_TARGET")
    if any(set(r)!=set(FIELDS) for r in rows):
        return dict(state="INVALID_ROW_SCHEMA")
    if any(type(r["id"]) is not str or not r["id"] for r in rows):
        return dict(state="INVALID_ID")
    if any(v>1 for v in Counter(r["id"] for r in rows).values()):
        return dict(state="DUPLICATE_ID")
    bucket=Counter()
    coverage=set()
    for r in rows:
        if type(r["kind"]) is not str or r["kind"] not in CONTRACT:
            return dict(state="UNKNOWN_KIND",row=r["id"])
        scope,basis,policy=CONTRACT[r["kind"]]
        valid_scenarios=("A","B") if scope is None else (scope,)
        if r["scenario"] not in valid_scenarios or r["basis"]!=basis or r["policy"]!=policy:
            return dict(state="BASIS_CONFLICT",row=r["id"])
        if (type(r["qty"]) is not int or type(r["rate"]) is not int
            or r["qty"]<=0 or r["rate"]<0):
            return dict(state="INVALID_QUANTITY_OR_RATE",row=r["id"])
        key=r["scenario"],r["kind"]
        coverage.add(key)
        bucket[key]+=r["qty"]*r["rate"]
    if coverage!={("history","retired")}|{(s,k) for s in ("A","B") for k in ("fixed","unit","reserve")}:
        return dict(state="INCOMPLETE_SCOPE")
    variants={}
    historic=bucket["history","retired"]
    for s in "AB":
        fixed,unit,reserve=(bucket[s,c] for c in ("fixed","unit","reserve"))
        build=fixed+n*unit
        variants[s]=dict(fixed=fixed,unit=unit,reserve=reserve,build=build,
                         allocated_average=str(F(build,n)),
                         planned_outlay=build+reserve,historical_plus_plan=historic+build+reserve)
    a,b=variants.values()
    slope=a["unit"]-b["unit"]
    crossing=str(F(b["fixed"]-a["fixed"],slope)) if slope else None
    score={s:x["build"] for s,x in variants.items()}
    return dict(state="PAPER_COMPARABLE",historic=historic,variants=variants,target=n,
                analytic_intersection=crossing,
                minimum_build=[s for s,v in score.items() if v==min(score.values())])

def changing(ident,**kw):
    return tuple(dict(r,**kw) if r["id"]==ident else r for r in ROWS)

def report():
    cases={f"target_{n}":evaluate(ROWS,n) for n in (1,4,5,6,8)}
    cases.update(
        invalid_target=evaluate(ROWS,0),
        duplicate=evaluate(ROWS+(ROWS[0],),8),
        wrong_reserve_basis=evaluate(changing("a-reserve",basis="unit"),8),
        wrong_history_scope=evaluate(changing("retired-tool",scenario="A"),8),
        bad_policy=evaluate(changing("a-kit",policy="multiply_target"),8),
        bogus_qty=evaluate(changing("b-drive",qty=True),8),
        missing_reserve=evaluate(tuple(r for r in ROWS if r["id"]!="b-reserve"),8))
    return dict(contract="BF096-paper-v1",currency="paper-credit",rows=ROWS,results=cases)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path)
    a=p.parse_args()
    payload=json.dumps(report(),sort_keys=True,indent=2)+"\n"
    if a.new_dir is None:
        print(payload,end="")
    else:
        a.new_dir.mkdir()
        (a.new_dir/"report.json").write_text(payload,encoding="utf-8")
