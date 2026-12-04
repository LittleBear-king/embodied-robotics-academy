import json
from pathlib import Path

KEY=("hall","caption")
OWN=("reader",8,"id-08")
TICKS=(0,2,5)
OTHER=("other",2,"id-02")


def replay(f):
    rows=f.get("initial",[])
    registry={}
    for scope,name,owner,generation,oid in rows:
        key=(scope,name)
        if key in registry:
            raise ValueError("duplicate key")
        registry[key]=(owner,generation,oid)
    trace=[]
    created=0
    end="open"
    for index, variant in enumerate(f["tries"][:len(TICKS)]):
        if variant not in ("plain","unknown","contended"):
            raise ValueError("variant")
        read=registry.get(KEY)
        if variant=="unknown":
            diff,decision="unknown","retry"
        elif read==OWN:
            diff,decision="equal","matched"
        elif read is not None:
            diff,decision="different","blocked"
        else:
            diff="different"
            if variant=="contended":
                registry[KEY]=OTHER
            if KEY in registry:
                decision="retry"
            else:
                registry[KEY]=OWN
                created+=1
                decision="claimed"
        trace.append([TICKS[index],diff,decision,registry.get(KEY)])
        if decision!="retry":
            end=decision
            break
        if index==len(TICKS)-1:
            end="exhausted"
    return {"end":end,"created":created,"trace":trace,
            "registry":[[*k,*v] for k,v in sorted(registry.items())]}


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__=="__main__":
    for f in load():
        print(f["name"],json.dumps(replay(f)))
