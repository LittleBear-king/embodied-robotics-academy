from fractions import Fraction as F
from pathlib import Path
import json


def pair(values,nonnegative=False):
    lo,hi=map(F,values)
    if lo>hi or (nonnegative and lo<0):
        raise ValueError("invalid paper range")
    return lo,hi


def evaluate(n,m,t):
    l,h=pair(n,True)
    a,b=pair(m,True)
    left,right=pair(t)
    c=(l*a,h*b)
    demand=(F(0) if left<=0<=right else min(abs(left),abs(right)),
            max(abs(left),abs(right)))
    margin=c[0]-demand[1],c[1]-demand[0]
    state="all pass" if margin[0]>=0 else ("all fail" if margin[1]<0 else "mixed")
    return dict(state=state,capacity=c,demand=demand,margin=margin)


def report(data):
    plan=[tuple(k) for k in data["plan"]]
    if len(plan)!=len(set(plan)) or any(len(k)!=3 or not all(k) for k in plan):
        raise ValueError("invalid paper plan")
    cards={}
    for card in data["cards"]:
        k=tuple(card["key"])
        if k in cards or k not in plan:
            raise ValueError("unplanned or duplicated input")
        cards[k]=card
    output=[]
    for k in plan:
        row=cards.get(k)
        if row is None:
            values=dict(state="unassessed",capacity=None,demand=None,margin=None)
        else:
            values=evaluate(row["N"],row["mu"],row["T"])
        output.append(dict(key=k,**values))
    return output


if __name__=="__main__":
    data=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps(report(data),sort_keys=True,default=str))
