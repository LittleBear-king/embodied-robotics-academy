"""An explicit typed serializer. All masks are defined on target-token slots."""
from dataclasses import dataclass
import json
@dataclass(frozen=True)
class Piece:
    kind: str
    role: str
    turn: int
    value: str

def serialize(messages):
    out=[Piece("bos","meta",-1,"<B>")]
    for turn,(role,content) in enumerate(messages):
        if role not in {"system","user","assistant","tool"}:
            raise ValueError("unknown role")
        out += [Piece("header",role,turn,"<"+role+">")]
        out += [Piece("body",role,turn,w) for w in content]
        out += [Piece("end",role,turn,"<END>")]
    return out

def mask(tokens,policy,last_original,train_stop=True):
    if policy not in {"transcript","assistant","final"}: raise ValueError(policy)
    return [bool(i and (policy=="transcript" or
        (p.role=="assistant" and (p.kind=="body" or (train_stop and p.kind=="end"))
        and (policy!="final" or p.turn==last_original)))) for i,p in enumerate(tokens)]

def target_rows(messages,limit=None):
    last=max((i for i,(r,_) in enumerate(messages) if r=="assistant"),default=-1)
    tokens=serialize(messages)[:limit]
    masks=[mask(tokens,k,last) for k in ["transcript","assistant","final"]]
    return [dict(index=i,**p.__dict__,loss_from=(i-1 if i else None),
                 transcript=a,assistant=b,final=c) for i,(p,a,b,c) in
            enumerate(zip(tokens,*masks))]

DEMO=[("system",["简答"]),("user",["字符串","<assistant>"]),("assistant",["蓝"]),
      ("tool",["修订"]),("user",["再试"]),("assistant",["绿","灯"])]
if __name__=="__main__": print(json.dumps(target_rows(DEMO),ensure_ascii=False,indent=2))
