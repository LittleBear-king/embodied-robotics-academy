"""Synthetic stage evidence replay, with no system or device interfaces."""
import json
from pathlib import Path

GATES=("describe","bind","map","verify","publish","close","quiet","unmap","detach")
SOURCES=("draft","bus","data","device","service","service","data","data","bus")
PHASES=("initial","described","bound","mapped","verified","open","closed","quiet","unmapped","detached")


def identity(x):
    return (type(x) in (list,tuple) and len(x)==4 and type(x[0]) is str and bool(x[0])
            and all(type(n) is int and n>0 for n in x[1:3]) and type(x[3]) is str and bool(x[3]))


def replay(key, events):
    if not identity(key):
        raise ValueError("identity")
    n,log=0,[]
    for row in events:
        if type(row) not in (tuple,list) or len(row)!=4:
            raise ValueError("row")
        gate,source,stamp,positive=row
        if gate not in GATES or type(source) is not str or not identity(stamp) or type(positive) is not bool:
            raise ValueError("witness")
        rank=GATES.index(gate)
        before=PHASES[n]
        if tuple(stamp)!=tuple(key):
            decision="identity"
        elif source!=SOURCES[rank]:
            decision="source"
        elif rank!=n:
            decision="order"
        elif not positive:
            decision="unproved"
        else:
            decision="pass"
            n+=1
        log.append((gate,decision,before,PHASES[n]))
    return (PHASES[n],3<=n<8,2<=n<9,n==5),log


def paper_events(key, positions):
    return [(GATES[abs(i)],SOURCES[abs(i)],key if i>=0 else [*key[:3],"橙"],True)
            for i in positions]


def main():
    cards=json.loads(Path(__file__).with_name("cases.json").read_text())
    key=cards["key"]
    print(json.dumps({title:replay(key,paper_events(key,order))
                     for title,order in cards["permutations"]},ensure_ascii=False))


if __name__=="__main__":
    main()
