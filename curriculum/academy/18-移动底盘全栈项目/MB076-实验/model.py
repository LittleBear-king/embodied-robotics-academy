from fractions import Fraction as F
from pathlib import Path
import json


def domain(start,end,region):
    if type(start) is not int or type(end) is not int or end<=start or not region:
        raise ValueError("empty or invalid classroom domain")
    if len(set(region))!=len(region):
        raise ValueError("ambiguous region")
    return tuple((t,c) for t in range(start,end) for c in region)


def table(rows):
    result={}
    for t,c,v in rows:
        if (t,c) in result:
            raise ValueError("duplicate paper observation")
        result[t,c]=v
    return result


def predict(dom,obs,hold_unknown):
    o=table(obs)
    n={"clear":0,"hit":0,"unknown":0}
    for cell in dom:
        state=o.get(cell,"unknown")
        if state not in n:
            raise ValueError("invalid synthetic observation")
        n[state]+=1
    reason="hit" if n["hit"] else "unknown" if n["unknown"] else "clear"
    return (reason=="hit" or (reason=="unknown" and hold_unknown),reason,n)


def reference(dom,world):
    w=table(world)
    positive=False
    complete=True
    for cell in dom:
        label=w.get(cell)
        if label is None:
            complete=False
        elif type(label) is not bool:
            raise ValueError("invalid paper truth")
        elif label:
            positive=True
    return True if positive else (False if complete else None)


def summarize(rows):
    out=dict(tp=0,tn=0,fp=0,fn=0,unscored=0)
    for p,t in rows:
        if t is None:
            out["unscored"]+=1
        else:
            out[("tp" if p else "fn") if t else ("fp" if p else "tn")]+=1
    def ratio(num,den):
        return str(F(num,den)) if den else None
    out["miss"]=ratio(out["fn"],out["fn"]+out["tp"])
    out["false"]=ratio(out["fp"],out["fp"]+out["tn"])
    return out


def evaluate(cards,hold_unknown):
    evidence={}
    labels=[]
    for card in cards:
        name=card["id"]
        if name in evidence:
            raise ValueError("duplicate event identity")
        d=domain(card["start"],card["end"],card["region"])
        p,reason,n=predict(d,card["obs"],hold_unknown)
        t=reference(d,card["world"])
        labels.append((p,t))
        evidence[name]=dict(wait=p,reason=reason,count=n,truth=t)
    return dict(events=evidence,score=summarize(labels))


if __name__=="__main__":
    cards=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps(dict(hard_only=evaluate(cards,False),hold_unknown=evaluate(cards,True)),sort_keys=True))
