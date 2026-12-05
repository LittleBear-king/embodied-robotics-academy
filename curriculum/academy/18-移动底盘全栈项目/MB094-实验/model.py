from itertools import permutations,product
from pathlib import Path
import json

AXES=("sX","sY","sZ")


def pose_count(evidence,proper):
    result=0
    for order,signs in product(permutations("xyz"),product((-1,1),repeat=3)):
        inversions=sum(order[i]>order[j] for i in range(3) for j in range(i+1,3))
        if proper and (-1)**inversions*signs[0]*signs[1]*signs[2]!=1:
            continue
        axes=dict(zip(AXES,[("+" if s==1 else "-")+a for a,s in zip(order,signs)]))
        if all(k not in evidence or axes[k]==evidence[k] for k in AXES):
            result+=1
    return result


def verify(spec,card):
    if (card["unit"],card["fixture"])!=(spec["unit"],spec["fixture"]):
        return dict(state="wrong scope",differences=None,missing=None,end_to_end=None,axes=None)
    observed=card["evidence"]
    nominal=spec["nominal"]
    if set(observed)-set(nominal):
        raise ValueError("undeclared paper witness")
    differences=sorted(k for k,v in observed.items() if v!=nominal[k])
    missing=sorted(set(nominal)-set(observed))
    view=None
    if all(k in observed for k in ("wL","wR","chA","chB")):
        marks={p:observed["w"+p] for p in ("L","R")}
        if all(observed[k] in marks for k in ("chA","chB")):
            view=[marks[observed[k]] for k in ("chA","chB")]
    return dict(state="mismatch" if differences else "incomplete" if missing else "paper match",
                differences=differences,missing=missing,end_to_end=view,
                axes=dict(all=pose_count(observed,False),proper=pose_count(observed,True)))


if __name__=="__main__":
    card=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps({c["id"]:verify(card["spec"],c) for c in card["cards"]},sort_keys=True))
