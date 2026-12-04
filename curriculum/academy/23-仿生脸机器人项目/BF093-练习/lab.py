"""Paper-only maintenance checks with exact rational comparison."""
import argparse
from fractions import Fraction
import json
from pathlib import Path

X = [-2,-1,0,1,2]
OLD = [-4,-2,0,2,4]
POLICY = {"paper-old":(0,0,2,2), "paper-new":(2,4,1,1)}
def fmt(q):
    v=Fraction(q)
    return str(v)


def judge(values, pair_key, rule, reference, sample_points):
    if pair_key != "paper-new" or rule not in POLICY or rule != pair_key:
        return dict(state="RULE_SCOPE", neutral=None, slope=None, difference=None, max_residual=None)
    if reference != "paper-check-zero" or sample_points != X or any(type(v) is not int for v in values) or len(values)!=5:
        return dict(state="UNKNOWN_INPUT", neutral=None, slope=None, difference=None, max_residual=None)
    n=values[2]
    b=Fraction(values[-1]-values[0],4)
    r=max(abs(Fraction(y)-n-b*x) for x,y in zip(X,values))
    lo,hi,glo,ghi=POLICY[rule]
    if r>Fraction(1,2):
        state="SHAPE_REJECT"
    elif not (lo<=n<=hi and glo<=b<=ghi):
        state="LIMIT_REJECT"
    else:
        state="PAPER_ACCEPT"
    return dict(state=state,neutral=fmt(n),slope=fmt(b),
                difference=[fmt(n-OLD[2]),fmt(b-Fraction(OLD[-1]-OLD[0],4))],
                max_residual=fmt(r))


def build():
    rows=[]
    def case(name, y, key="paper-new", rule="paper-new", ref="paper-check-zero", xs=None):
        xs=X if xs is None else xs
        rows.append(dict(case=name, identity=key, rule=rule, reference=ref,
                         x=xs, y=y, **judge(y,key,rule,ref,xs)))
    case("nominal",[1,2,3,4,5])
    case("asymmetric",[1,3,3,4,5])
    case("same_old_geometry",OLD)
    case("origin_only",[-1,1,3,5,7])
    case("slope_only",[-2,-1,0,1,2])
    case("lower_edge",[0,1,2,3,4])
    case("upper_edge",[2,3,4,5,6])
    case("outside",[3,4,5,6,7])
    case("half_residual",[0,2,3,4,6])
    case("obsolete_rule",[1,2,3,4,5],rule="paper-old")
    case("wrong_asset",[1,2,3,4,5],key="paper-other")
    case("reference_changed",[1,2,3,4,5],ref="paper-check-other")
    case("missing_interior",[1,None,3,4,5])
    case("shifted_grid",[1,2,3,4,5],xs=[-2,-1,0,1,3])
    return dict(contract="BF093-synthetic-v1", reference={"asset":"paper-old","x":X,"y":OLD},
                policy=POLICY,cases=rows)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path)
    a=p.parse_args()
    payload=json.dumps(build(),sort_keys=True,indent=2)+"\n"
    if a.new_dir is None:
        print(payload,end="")
    else:
        a.new_dir.mkdir()
        (a.new_dir/"report.json").write_text(payload,encoding="utf-8")
