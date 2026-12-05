from fractions import Fraction as F
from pathlib import Path
from collections import defaultdict
import json


def mean(a):
    return sum(a)/len(a)


def evaluate(card):
    tol=F(card["tolerance"])
    if tol<0:
        raise ValueError("negative paper tolerance")
    seen=set()
    def values(seq):
        out=[]
        for key,v in seq:
            if not key or key in seen:
                raise ValueError("duplicate paper observation")
            seen.add(key)
            out.append(F(v))
        return out
    by=defaultdict(dict)
    used=set()
    for row in card["training"]:
        k=row["unit"]
        if k in used:
            raise ValueError("duplicate paper unit")
        used.add(k)
        by[row["batch"]][k]=values(row["reads"])
    sample_counts={len(xs) for b in by.values() for xs in b.values()}
    sizes={len(b) for b in by.values()}
    if len(by)<2 or len(sample_counts)!=1 or min(sample_counts)<2 or len(sizes)!=1 or min(sizes)<2:
        raise ValueError("unbalanced or deficient paper design")
    ran=next(iter(sample_counts))
    units=next(iter(sizes))
    avg={b:{k:mean(v) for k,v in rows.items()} for b,rows in by.items()}
    batch={k:mean(tuple(v.values())) for k,v in avg.items()}
    common=mean(tuple(batch.values()))
    ss=dict(repeat=sum((y-avg[b][k])**2 for b in by for k in by[b] for y in by[b][k]),
            unit=ran*sum((a-batch[b])**2 for b in avg for a in avg[b].values()),
            batch=ran*units*sum((a-common)**2 for a in batch.values()))
    ss["total"]=sum((y-common)**2 for groups in by.values() for rows in groups.values() for y in rows)
    comparisons={}
    for row in card["holdout"]:
        key=row["unit"]
        if key in used:
            raise ValueError("paper unit crosses or repeats roles")
        used.add(key)
        enrollment=values(row["enroll"])
        evaluation=values(row["eval"])
        prediction={"global":common,"batch":batch.get(row["batch"]),
                    "individual":mean(enrollment) if enrollment else None}
        answer={}
        for mode,p in prediction.items():
            if p is None or not evaluation:
                answer[mode]=None
            else:
                error=[abs(y-p) for y in evaluation]
                answer[mode]=dict(prediction=p,max_error=max(error),mae=mean(error),
                                  passed=max(error)<=tol)
        comparisons[key]=answer
    return dict(ss=ss,means=dict(global_mean=common,batches=batch),holdouts=comparisons)


if __name__=="__main__":
    card=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps(evaluate(card),sort_keys=True,default=str))
