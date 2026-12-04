from argparse import ArgumentParser
from dataclasses import dataclass, replace
from fractions import Fraction as F
from pathlib import Path
import csv
import sys

DRIVES={
    "A":(0,1,2,3,2,1,0,0),
    "B":(0,2,4,3,1,0,2,0),
    "C":(0,1,3,4,2,0,1,0),
    "D":(0,2,4,4,3,2,1,0),
}


@dataclass(frozen=True)
class Row:
    take: str
    origin: str
    i: int
    u: int
    prev: int
    width: int
    opening: int


def make():
    out=[]
    for take,drive in DRIVES.items():
        prev=0
        for i,u in enumerate(drive):
            dw,do=(2,-1) if take=="D" else (0,0)
            out.append(Row(take,"origin-"+take,i,u,prev,24-2*u-prev+dw,4+u+2*prev+do))
            prev=u
    return tuple(out)


def check_split(train,test):
    if not train or not test:
        return "empty-split"
    if {r.take for r in train} & {r.take for r in test}:
        return "shared-take"
    if {r.origin for r in train} & {r.origin for r in test}:
        return "shared-origin"
    for block in (train,test):
        for take in {r.take for r in block}:
            if sorted(r.i for r in block if r.take==take)!=list(range(8)):
                return "incomplete-take"
    return "grouped"


def feat(r,history):
    return (1,r.u,r.prev) if history else (1,r.u)


def fit(records,history,metric):
    x=[feat(r,history) for r in records]
    y=[getattr(r,metric) for r in records]
    n=len(x[0])
    # Solve normal equations by exact rational elimination.
    a=[[F(sum(v[i]*v[j] for v in x)) for j in range(n)]
        +[F(sum(v[i]*w for v,w in zip(x,y)))] for i in range(n)]
    for i in range(n):
        pivot=next((j for j in range(i,n) if a[j][i]),None)
        if pivot is None:
            raise ValueError("rank deficient")
        a[i],a[pivot]=a[pivot],a[i]
        q=a[i][i]
        a[i]=[k/q for k in a[i]]
        for j in range(n):
            if j!=i:
                f=a[j][i]
                a[j]=[u-f*v for u,v in zip(a[j],a[i])]
    return tuple(r[-1] for r in a)


def predict(r,coefs,history):
    return sum(a*b for a,b in zip(feat(r,history),coefs))


def main():
    arg=ArgumentParser()
    arg.add_argument("--new-dir",type=Path)
    out=arg.parse_args().new_dir
    data=make()
    tr=tuple(r for r in data if r.take!="D")
    te=tuple(r for r in data if r.take=="D")
    audit=(
        ("whole-D",tr,te,"grouped"),
        ("interleaved",tuple(r for r in data if r.i%2==0),
          tuple(r for r in data if r.i%2==1),"shared-take"),
        ("same-source-new-name",tr+tuple(replace(r,take="D-copy") for r in te),te,"shared-origin"),
        ("cropped-test",tr,te[:-1],"incomplete-take"),
        ("empty-test",tr,(),"empty-split"),
    )
    splits=[]
    for name,train,test,expected in audit:
        actual=check_split(train,test)
        if actual!=expected: raise RuntimeError((name,actual))
        splits.append((name,len(train),len(test),actual))
    stats,raw,models=[],[],[]
    for mode,history in (("with-history",True),("current-only",False)):
        for metric in ("width","opening"):
            model=fit(tr,history,metric)
            models.append((mode,metric,*model,*(("n/a",) if not history else ())))
            errors=[]
            for r in te:
                pred=predict(r,model,history)
                y=getattr(r,metric)
                e=pred-y
                raw.append((mode,metric,r.take,20*r.i,r.u,r.prev,y,pred,e))
                errors.append(e)
            stats.append((mode,metric,len(errors),sum(map(abs,errors))/len(errors),max(map(abs,errors))))
    if [r[2:] for r in models[:2]]!=[(24,-2,-1),(4,1,2)]:
        raise RuntimeError(models)
    if stats[0][3:]!=(2,2) or stats[1][3:]!=(1,1):
        raise RuntimeError(stats)
    # An intentionally invalid, test-label-dependent offset; never a validation score.
    warning=[]
    for metric in ("width","opening"):
        coeff=fit(tr,True,metric)
        first=te[0]
        leak=getattr(first,metric)-predict(first,coeff,True)
        illicit=[predict(r,coeff,True)+leak-getattr(r,metric) for r in te]
        if any(illicit): raise RuntimeError("leakage witness")
        warning.append((metric,leak,"zero on same heldout clip","invalid-test-label-use"))
    try:
        fit((tr[0],tr[0]),True,"width")
    except ValueError:
        pass
    else:
        raise RuntimeError("rank gate")
    header=("model","output","heldout_frames","heldout_mae","heldout_max_abs")
    if out is not None:
        out.mkdir()
        for name,h,values in (
            ("scores.csv",header,stats),
            ("split-audit.csv",("case","train_rows","test_rows","decision"),splits),
            ("samples.csv",("take","origin","time_ms","drive","previous_drive","width","opening"),
             [(r.take,r.origin,20*r.i,r.u,r.prev,r.width,r.opening) for r in data]),
            ("models.csv",("model","output","intercept","current_coef","previous_coef"),models),
            ("predictions.csv",("model","output","take","time_ms","drive","previous_drive",
                                "actual","predict","signed_error"),raw),
            ("invalid-leak.csv",("output","offset_from_test_label","apparently_good","validity"),warning),
        ):
            with (out/name).open("x",encoding="utf-8",newline="") as f:
                csv.writer(f,lineterminator="\n").writerows([h,*values])
    csv.writer(sys.stdout,lineterminator="\n").writerows([header,*stats])


if __name__=="__main__":
    main()
