import json
from pathlib import Path


def replay(f):
    gen=1
    value=None
    active=set()
    exists=False
    receipt=False
    observed=[]
    trace=[]
    for kind,g,arg in f["events"]:
        if kind=="create" and not exists and g==gen+(1 if receipt else 0):
            gen,exists,value,receipt=g,True,None,False
            result="created"
        elif g!=gen or not exists:
            result="wrong-generation"
        elif kind=="attach":
            before=len(active)
            active.add(arg)
            result="attached" if len(active)>before else "same-attachment"
        elif kind=="write" and arg[0] in active:
            value=arg[1]
            result="recorded"
        elif kind=="read" and arg in active:
            observed.append([gen,arg,value])
            result="read"
        elif kind=="detach" and arg in active:
            active.remove(arg)
            result="detached"
        elif kind=="retire":
            if arg!="owner-confirmed":
                result="no-approval"
            elif active:
                result="busy"
            else:
                exists,receipt,value=False,True,None
                result="tombstone"
        else:
            result="not-applicable"
        trace.append([kind,g,result,gen,exists,sorted(active)])
    return dict(generation=gen,exists=exists,active=sorted(active),value=value,
                observed=observed,trace=trace)


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__=="__main__":
    for f in load():
        print(f["name"],json.dumps(replay(f)))
