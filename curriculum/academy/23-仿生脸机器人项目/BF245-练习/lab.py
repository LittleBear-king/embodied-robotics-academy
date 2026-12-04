from argparse import ArgumentParser
from collections import Counter
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from pathlib import Path
import csv
import sys

SEGMENTS=("closure-like","release-like","steady-like","changed-regime")
PARAMS=dict(zip(SEGMENTS,((4,2),(6,3),(8,0),(7,2))))
CUES={"A":(-1,-1,1,1,-1),"B":(1,1,-1,-1,1),
      "C":(-1,1,1,-1,-1),"D":(1,-1,-1,1,1)}
SCOPE="toy-sequence-v1"


@dataclass(frozen=True)
class Observation:
    episode: str
    root: str
    segment: str
    i: int
    cue: int
    target: int | None
    scope: str=SCOPE


def fixture():
    out=[]
    for episode,cues in CUES.items():
        for segment,(base,weight) in PARAMS.items():
            for i,q in enumerate(cues):
                h=0 if i==0 else cues[i-1]
                if segment=="changed-regime" and episode in ("C","D"):
                    weight_here=-weight
                else:
                    weight_here=weight
                y=None if i==0 else base+q+weight_here*h
                out.append(Observation(episode,"root-"+episode,segment,i,q,y))
    return tuple(out)


def group_check(train,test):
    if not train or not test:return "empty"
    if {x.episode for x in train}&{x.episode for x in test}:return "shared-episode"
    if {x.root for x in train}&{x.root for x in test}:return "shared-root"
    if any(x.scope!=SCOPE for x in train+test):return "wrong-scope"
    for block in (train,test):
        for ep in {x.episode for x in block}:
            for seg in SEGMENTS:
                if sorted(x.i for x in block if x.episode==ep and x.segment==seg)!=list(range(5)):
                    return "incomplete-segment"
    return "grouped"


def rows(items):
    key={(x.episode,x.segment,x.i):x for x in items}
    if len(key)!=len(items):raise ValueError("duplicate time key")
    for x in items:
        if x.i==0 or x.target is None:continue
        before=key.get((x.episode,x.segment,x.i-1))
        if before is None or before.root!=x.root or before.scope!=x.scope:
            yield x,None
        else:
            yield x,before.cue


def fit(train):
    models={}
    for s in SEGMENTS:
        r=[(x.cue,h,x.target) for x,h in rows(train) if x.segment==s]
        joint=Counter((c,h) for c,h,y in r)
        if set(joint)!={(-1,-1),(-1,1),(1,-1),(1,1)} or len(set(joint.values()))!=1:
            raise ValueError("balanced fit precondition")
        n=len(r)
        models[s]=tuple(Q(sum((1,c,h)[i]*y for c,h,y in r),n)
                        for i in range(3))
    return models


def evaluate(test,models):
    checks=[]; dropped=[]
    for x,h in rows(test):
        if h is None:
            dropped.append((x.episode,x.segment,x.i))
            continue
        b,w,v=models[x.segment]
        static=b+w*x.cue
        history=static+v*h
        checks.append((x.episode,x.segment,x.i,20*x.i,x.cue,h,x.target,static,history,
                       abs(static-x.target),abs(history-x.target)))
    return checks,dropped


def main():
    p=ArgumentParser()
    p.add_argument("--new-dir",type=Path)
    d=p.parse_args().new_dir
    data=fixture()
    tr=tuple(x for x in data if x.episode in ("A","B"))
    te=tuple(x for x in data if x.episode in ("C","D"))
    variants=(
      ("whole-episodes",tr,te,"grouped"),
      ("alternate-frames",tuple(x for x in data if x.i%2),tuple(x for x in data if not x.i%2),"shared-episode"),
      ("renamed-copy",tr+tuple(replace(x,episode=x.episode+"-copy") for x in te),te,"shared-root"),
      ("missing-context",tr,te[1:],"incomplete-segment"),
      ("wrong-scope",tr,(replace(te[0],scope="wrong"),*te[1:]),"wrong-scope"),
      ("missing-test",tr,(),"empty"),
    )
    audit=[]
    for name,a,b,expected in variants:
        state=group_check(a,b)
        if state!=expected:raise RuntimeError((name,state))
        audit.append((name,len(a),len(b),state))
    models=fit(tr)
    try:
        fit(tr[1:])
    except ValueError as exc:
        if str(exc)!="balanced fit precondition":raise
    else:
        raise RuntimeError("unbalanced fit was accepted")
    replay,dropped=evaluate(te,models)
    if dropped or len(replay)!=32:raise RuntimeError("paired mask")
    sample,drops=evaluate(te[1:],models)
    if drops!=[("C","closure-like",1)] or len(sample)!=31:
        raise RuntimeError("missing history did not drop both models")
    stats=[]
    gold=((2,0),(3,0),(0,0),(2,4))
    for seg,expect in zip(SEGMENTS,gold):
        records=[x for x in replay if x[1]==seg]
        n=len(records)
        left,right=(sum(x[i] for x in records)/n for i in (9,10))
        if (left,right)!=expect:raise RuntimeError((seg,left,right))
        stats.append((seg,n,left,right,left-right,
                      "benefits" if left>right else "worse" if left<right else "unchanged"))
    per_clip=[]
    for ep in ("C","D"):
        for seg in SEGMENTS:
            rs=[r for r in replay if r[:2]==(ep,seg)]
            per_clip.append((ep,seg,len(rs),*(sum(r[j] for r in rs)/len(rs) for j in (9,10))))
    head=("segment","common_frames","memoryless_mae","history_mae",
          "gain_positive_better","comparison")
    if d is not None:
        d.mkdir()
        for name,h,s in (
          ("scores.csv",head,stats),
          ("clip-scores.csv",("episode","segment","common_frames","memoryless_mae","history_mae"),per_clip),
          ("split-audit.csv",("case","train_rows","test_rows","status"),audit),
          ("stimulus.csv",("episode","root","segment","index","relative_ms","cue",
                           "target","scope"),[(x.episode,x.root,x.segment,x.i,20*x.i,x.cue,
                                               x.target if x.target is not None else "context-only",x.scope)
                                              for x in data]),
          ("predictions.csv",("episode","segment","index","relative_ms","cue","previous_cue",
                              "target","memoryless","history","memoryless_abs","history_abs"),replay),
          ("parameters.csv",("segment","intercept","shared_current","history_extra"),
           [(s,*models[s]) for s in SEGMENTS]),
          ("missing-context.csv",("episode","segment","index","result"),
           [(*x,"excluded-from-both") for x in drops])):
            with (d/name).open("x",encoding="utf-8",newline="") as f:
                csv.writer(f,lineterminator="\n").writerows([h,*s])
    csv.writer(sys.stdout,lineterminator="\n").writerows([head,*stats])


if __name__=="__main__":
    main()
