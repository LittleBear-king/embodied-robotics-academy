"""Pure paper graph sample comparison; no tracing or system interfaces."""
import json
from pathlib import Path


def word(x):
    return type(x) is str and bool(x)


def number(x):
    return type(x) is int and x >= 0


def key(x):
    return type(x) is list and len(x)==3 and number(x[0]) and number(x[1]) and word(x[2])


def choices(x):
    return type(x) is list and all(word(a) for a in x) and len(set(x))==len(x)


def shape(c):
    return (type(c) is list and len(c)==4 and all(word(c[i]) for i in (0,1,3))
            and number(c[2]) and c[2]>0)


def graph(card,target,scope):
    if card["complete"] is not True or type(card["lost"]) is not int or card["lost"]!=0:
        return "coverage",None
    stack=[]
    used=set()
    closed={}
    children={}
    last=-1
    root=None
    for row in card["events"]:
        if type(row) is not list or len(row)!=7:
            raise ValueError("event shape")
        edge,owner,clock,time,id_,parent,name=row
        if (edge not in ("in","out") or not key(owner) or not word(clock) or not number(time)
                or time>=card["contract"][2] or not word(id_) or (parent is not None and not word(parent))
                or not word(name)):
            raise ValueError("event fields")
        if owner!=target:
            continue
        if clock!=card["contract"][3]:
            return "clock",None
        if time<last or name not in scope:
            return "structure",None
        last=time
        if edge=="in":
            if id_ in used or parent!=(stack[-1][0] if stack else None) or (not stack and root is not None):
                return "structure",None
            if not stack:
                root=id_
            used.add(id_)
            children[id_]=[]
            stack.append((id_,parent,name,time))
        else:
            if not stack or (id_,parent,name)!=stack[-1][:3]:
                return "structure",None
            _,_,_,start=stack.pop()
            span=time-start
            closed[id_]=(span,span-sum(children[id_]))
            if parent is not None:
                children[parent].append(span)
    if stack or root is None:
        return "missing",None
    return "complete",closed[root]


def compare(environment,target,scope,baseline,sample):
    if (type(environment) is not list or len(environment)!=3 or not all(word(x) for x in environment)
            or not key(target) or not choices(scope) or not scope or not shape(baseline["contract"])):
        raise ValueError("course contract")
    for role,card in (("baseline",baseline),("sample",sample)):
        if card["environment"]!=environment or not shape(card["contract"]) or card["contract"]!=baseline["contract"]:
            return role+"-contract",None,None,None
        if not choices(card["enabled"]) or set(card["enabled"])!=set(scope):
            return role+"-scope",None,None,None
    btag,b=graph(baseline,target,scope)
    stag,s=graph(sample,target,scope)
    if b is None or s is None:
        return btag+"/"+stag,b,s,None
    return "paired",b,s,tuple(end-start for start,end in zip(b,s))


def main():
    data=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps(compare(**data),ensure_ascii=False))


if __name__=="__main__":
    main()
