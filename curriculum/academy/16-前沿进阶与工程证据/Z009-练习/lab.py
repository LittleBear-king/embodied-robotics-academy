"""Finite exact residuals from fictional single-pendulum snapshots."""
import argparse
from fractions import Fraction as Q
import json
from pathlib import Path

FEATURES = {"baseline": (5,0), "gravity_alias":(7,0), "damping_candidate":(5,2)}
# ID, partition, sine, angular rate; explicit additional acceleration, gate status.
ROWS = (
 ("fit_positive","fit",Q(3,5),Q(3,5),0,"eligible"),
 ("fit_negative","fit",Q(-3,5),Q(-3,5),0,"eligible"),
 ("hold_positive","hold",Q(3,5),Q(-3,5),0,"eligible"),
 ("hold_negative","hold",Q(-3,5),Q(3,5),0,"eligible"),
 ("hold_release_positive","hold",Q(3,5),0,0,"eligible"),
 ("hold_release_negative","hold",Q(-3,5),0,0,"eligible"),
 ("new_positive","challenge",Q(4,5),Q(6,5),Q(-1,5),"eligible"),
 ("new_negative","challenge",Q(-4,5),Q(-6,5),Q(1,5),"eligible"),
 ("unknown_scale","hold",Q(3,5),600,0,"unit_unverified"),
 ("different_instant","hold",Q(-3,5),Q(3,5),0,"time_unpaired"),
)
PARTITIONS=("fit","hold","challenge")

def estimate(k,d,s,w):
    return -k*s-d*w

def accepted(row):
    name,part,s,w,extra,gate=row
    if gate!="eligible":
        return dict(id=name,partition=part,gate=gate,observed=None,predicted=None,residual=None)
    obs=estimate(5,2,s,w)+extra
    pred={n:estimate(k,d,s,w) for n,(k,d) in FEATURES.items()}
    r={n:obs-e for n,e in pred.items()}
    return dict(id=name,partition=part,gate=gate,observed=str(obs),
                predicted={n:str(e) for n,e in pred.items()},residual={n:str(e) for n,e in r.items()})

def percentile_info(vals):
    n=len(vals)
    return dict(mean=str(sum(vals)/n),mae=str(sum(abs(v) for v in vals)/n),
                mse=str(sum(v*v for v in vals)/n),max_abs=str(max(abs(v) for v in vals)))

def gram(rows,part):
    sw=[(s,w) for _,p,s,w,_,g in rows if p==part and g=="eligible"]
    ss=sum(s*s for s,w in sw); ww=sum(w*w for s,w in sw); cross=sum(s*w for s,w in sw)
    det=ss*ww-cross*cross
    return dict(gram=[str(ss),str(cross),str(ww)],determinant=str(det),
                rank=2 if det else 1 if ss or ww else 0)

def build():
    out=[accepted(row) for row in ROWS]
    by_part={}
    for part in PARTITIONS:
        r=[row["residual"] for row in out if row["partition"]==part and row["gate"]=="eligible"]
        by_part[part]=dict(count=len(r),coverage=gram(ROWS,part),
                       metrics={n:percentile_info([Q(item[n]) for item in r]) for n in FEATURES})
    return dict(schema="Z009-synthetic-residuals-v1",residual_convention="observed_minus_prediction",
           same_snapshot_required=True,rows=out,partitions=by_part)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    d=p.parse_args().new_dir; d.mkdir()
    (d/"report.json").write_text(json.dumps(build(),indent=2,sort_keys=True)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
