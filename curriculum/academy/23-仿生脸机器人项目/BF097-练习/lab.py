"""Fixed fictional paired-expression reviews. No recordings, people or RNG."""
import argparse
from fractions import Fraction as F
import json
from math import comb
from pathlib import Path

CONTEXT={"strength":3,"duration_slots":8,"camera":"paper-front-v1"}
ORDER={f"R{i}":"AB" if i<=4 else "BA" for i in range(1,9)}
PAIRS=[(5,3),(4,3),(4,3),(3,3),(4,3),(5,3),(4,3),(3,4)]


def record(i,first,second):
    key=f"R{i}"
    return dict(key=key,order=ORDER[key],responses=[
        dict(label=k,score=v,context=CONTEXT.copy())
        for k,v in zip(ORDER[key],(first,second))
    ])


ROWS=tuple(record(i,*s) for i,s in enumerate(PAIRS,1))

def evaluate(rows):
    seen=set()
    cells={"AB":[],"BA":[]}
    for r in rows:
        key=r["key"]
        if key not in ORDER:
            return dict(state="UNKNOWN_PAIR",key=key)
        if key in seen:
            return dict(state="DUPLICATE_PAIR",key=key)
        seen.add(key)
        if r["order"]!=ORDER[key]:
            return dict(state="ORDER_MISMATCH",key=key)
        responses=r["responses"]
        if len(responses)!=2:
            return dict(state="PAIR_SIZE",key=key)
        if [x["label"] for x in responses]!=list(r["order"]):
            return dict(state="POSITION_MISMATCH",key=key)
        for response in responses:
            if response["context"]!=CONTEXT:
                return dict(state="CONTEXT_MISMATCH",key=key)
            score=response["score"]
            if type(score) is not int or not 1<=score<=5:
                return dict(state="SCORE_UNSUPPORTED",key=key)
        scores={x["label"]:x["score"] for x in responses}
        cells[r["order"]].append(scores["A"]-scores["B"])
    if seen!=set(ORDER):
        return dict(state="INCOMPLETE_SCHEDULE",missing=sorted(set(ORDER)-seen))

    def summarize(ds):
        return dict(n=len(ds),A=sum(x>0 for x in ds),B=sum(x<0 for x in ds),
                    ties=ds.count(0),mean_numeric_gap=str(F(sum(ds),len(ds))))
    pooled=summarize(cells["AB"]+cells["BA"])
    a,b=pooled["A"],pooled["B"]
    n=a+b
    p=None if not n else str(min(F(1),F(2*sum(comb(n,i) for i in range(min(a,b)+1)),2**n)))
    return dict(state="PAPER_COMPARABLE",by_order={k:summarize(v) for k,v in cells.items()},
                pooled=pooled,first_preferred=sum(x>0 for x in cells["AB"])+sum(x<0 for x in cells["BA"]),
                second_preferred=sum(x<0 for x in cells["AB"])+sum(x>0 for x in cells["BA"]),
                all_planned=len(ORDER), toy_exact_sign_probability=p)


def altered(**kw):
    return (dict(ROWS[0],**kw),*ROWS[1:])


def one_response(**kw):
    a,b=ROWS[0]["responses"]
    return altered(responses=[dict(a,**kw),b])


def report():
    a,b=ROWS[0]["responses"]
    cases={
        "primary":evaluate(ROWS),
        "arrival_reversed":evaluate(ROWS[::-1]),
        "unknown":evaluate(altered(key="R99")),
        "duplicate":evaluate((ROWS[0],*ROWS)),
        "wrong_order":evaluate(altered(order="BA")),
        "wrong_position":evaluate(altered(responses=[b,a])),
        "one_response":evaluate(altered(responses=[a])),
        "strength":evaluate(one_response(context=dict(CONTEXT,strength=4))),
        "duration":evaluate(one_response(context=dict(CONTEXT,duration_slots=9))),
        "camera":evaluate(one_response(context=dict(CONTEXT,camera="paper-side-v1"))),
        "bad_score":evaluate(one_response(score=True)),
        "missing_pair":evaluate(ROWS[:-1]),
    }
    return dict(contract="BF097-paper-v1", context=CONTEXT, planned=ORDER, inputs=ROWS, results=cases)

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
