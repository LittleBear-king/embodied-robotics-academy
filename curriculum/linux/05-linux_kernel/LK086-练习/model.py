"""Synthetic room/tile lookup only; never opens or interprets real symbols."""
import json
from pathlib import Path


def nat(n):
    return type(n) is int and n>=0


def word(w):
    return type(w) is str and bool(w)


def spans(rows, width, want_words=False):
    for row in rows:
        if (type(row) is not list or len(row)!=width or not nat(row[0]) or not nat(row[1])
                or row[0]>=row[1] or (want_words and not word(row[2]))):
            raise ValueError("invalid span")


def frame(pos,maps,catalog,arch):
    if not nat(pos):
        raise ValueError("synthetic slot")
    for row in maps:
        if (type(row) is not list or len(row)!=6 or not all(word(row[i]) for i in (0,1,5))
                or not nat(row[2]) or not nat(row[3]) or row[2]>=row[3] or not nat(row[4])):
            raise ValueError("room shape")
    room=[m for m in maps if m[2]<=pos<m[3]]
    if len(room)!=1:
        return ("ambiguous-room" if room else "no-room",None)
    image,build,start,end,origin,tag=room[0]
    if tag not in catalog:
        return "missing-deck",None
    deck=catalog[tag]
    if (image,build,arch)!=(deck["image"],deck["build"],deck["arch"]):
        return "identity",None
    spans(deck["spans"],3,True)
    q=origin+pos-start
    matches=[(name,q-a) for a,b,name in deck["spans"] if a<=q<b]
    if len(matches)!=1:
        return ("ambiguous-label" if matches else "no-label",None)
    name,within=matches[0]
    return "named",(image,build,name,within)


def inspect(environment,target,plan,catalog,baseline,sample):
    if (type(environment) is not list or len(environment)!=3 or not all(map(word,environment))
            or type(target) is not list or len(target)!=3 or not nat(target[0]) or not nat(target[1])
            or not word(target[2]) or type(plan) is not list or len(plan)!=2 or not word(plan[0])
            or not nat(plan[1]) or not plan[1]):
        raise ValueError("paper contract")
    results=[]
    for side,card in (("baseline",baseline),("sample",sample)):
        if card["environment"]!=environment or card["target"]!=target:
            return side+"-identity",None,None
        if card["plan"]!=plan:
            return side+"-scope",None,None
        if card["coverage"] is not True or len(card["frames"])!=plan[1]:
            return side+"-coverage",None,None
        results.append([frame(f,card["maps"],catalog,environment[1]) for f in card["frames"]])
    b,s=results
    if any(tag!="named" for tag,_ in b+s):
        return "partial",b,s
    return ("same" if b==s else "different"),b,s


def main():
    print(json.dumps(inspect(**json.loads(Path(__file__).with_name("cases.json").read_text())),
                     ensure_ascii=False))


if __name__=="__main__":
    main()
