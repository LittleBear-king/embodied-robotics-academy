"""Independent views of two paper pictures, never touches a target."""
from dataclasses import dataclass

@dataclass(frozen=True)
class View:
    mode: str
    baseline: str
    before: tuple
    after: tuple

def review(record):
    if record.mode not in ("cold","warm") or record.baseline not in ("trusted","unknown"):
        raise ValueError("invalid paper context")
    pre,post=record.before,record.after
    for picture in (pre,post):
        if (type(picture) is not tuple or len(picture)!=6
            or any(type(n) is not int or not 0<=n<=255 for n in picture)):
            raise ValueError("invalid paper picture")
    zeros=("nonzero" if any(post[1:3]) else
           "clear-witness" if any(pre[1:3]) else "zero-seen")
    guards="same" if (pre[0],pre[3])==(post[0],post[3]) else "changed"
    keep="unknown"
    if record.mode=="warm" and record.baseline=="trusted":
        keep="same" if pre[4:]==post[4:] else "changed"
    return zeros,guards,keep
