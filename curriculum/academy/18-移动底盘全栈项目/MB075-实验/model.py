from fractions import Fraction as F
from pathlib import Path
import json


def register(rows):
    idx={}
    for row in rows:
        key=tuple(row["key"])
        if len(key)!=4 or not all(isinstance(s,str) and s for s in key) or key in idx:
            raise ValueError("invalid or duplicate synthetic key")
        T,A,O,M=(F(row[x]) for x in ("T","A","O","M"))
        if min(T,O,M)<0 or A<=0:
            raise ValueError("invalid synthetic budget parameters")
        idx[key]=(T,A,O,M,frozenset(row["requires"]))
    return idx


def decide(idx, grades, task, obs, length):
    version,chassis,berth,epoch=task
    supplied,load,witness=obs
    if not all(isinstance(x,str) and x for x in task):
        raise ValueError("missing task identity")
    if supplied!=epoch:
        return ("stale",None,None,None)
    if not isinstance(load,str) or not load:
        return ("unknown",None,None,None)
    key=(version,chassis,berth,load)
    if key not in idx:
        return ("unregistered",None,None,None)
    T,A,O,M,requires=idx[key]
    if not requires.issubset(witness):
        return ("witness missing",key,None,None)
    d=F(length)
    values=set(map(F,grades))
    if d<0 or not values or min(values)!=0:
        raise ValueError("invalid synthetic length or grade set")
    for speed in sorted(values,reverse=True):
        spent=O+M+speed*T+speed*speed/(2*A)
        if spent<=d:
            return ("positive" if speed else "zero only",key,str(speed),str(spent))
    return ("no grade",key,None,None)


if __name__=="__main__":
    fixture=json.loads(Path(__file__).with_name("cases.json").read_text())
    index=register(fixture["registry"])
    print(json.dumps({name:decide(index,fixture["grades"],task,obs,d)
                      for name,task,obs,d in fixture["cards"]},sort_keys=True))
