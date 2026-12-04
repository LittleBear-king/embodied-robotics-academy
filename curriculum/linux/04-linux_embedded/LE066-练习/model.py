from fractions import Fraction
import math
import json
from pathlib import Path

def interval(xs):
    if (not isinstance(xs,list) or len(xs)!=2 or
        any(type(x) is not int or x<0 for x in xs) or xs[0]>xs[1]):
        raise ValueError("interval")
    return xs

def rate(xs):
    if (not isinstance(xs,list) or len(xs)!=2 or
        any(type(x) is not int for x in xs) or xs[0]<0 or xs[1]<=0):
        raise ValueError("ratio")
    return Fraction(*xs)

def write(c):
    n, s, m, b = (interval(c[k]) for k in ("records","size","metadata","base"))
    if not isinstance(c["ratio"],list) or len(c["ratio"])!=2:
        raise ValueError("ratio interval")
    a = [rate(x) for x in c["ratio"]]
    if a[0]>a[1]:
        raise ValueError("ratio order")
    msg = [n[i]*s[i] for i in range(2)]
    archive = [math.ceil(msg[i]*a[i]) for i in range(2)]
    post_log = [msg[i]+archive[i]+m[i] for i in range(2)]
    pre_log = [archive[i]+m[i] for i in range(2)]
    media = c["media"]
    pre_total = [pre_log[i]+b[i] for i in range(2)]
    post_total = [post_log[i]+b[i] for i in range(2)]
    if media is not None:
        if not isinstance(media,list) or len(media)!=2:
            raise ValueError("media ratio")
        media = [rate(x) for x in media]
        if media[0] > media[1]:
            raise ValueError("media ratio order")
        media = {"pre": [math.ceil(pre_total[i]*media[i]) for i in range(2)],
                 "post": [math.ceil(post_total[i]*media[i]) for i in range(2)]}
    return dict(payload=msg, archive=archive, pre_log=pre_log, post_log=post_log,
                pre_total=pre_total, post_total=post_total, media=media)

def rotate(c):
    keys = {"raw","other","archive","remove"}
    order = c["order"]
    if len(order)!=4 or set(order)!=keys or order.index("raw")>order.index("archive"):
        raise ValueError("event order")
    vals = [c[k] for k in keys|{"start","cap"}]
    if any(type(v) is not int or v<0 for v in vals) or c["remove"]>c["start"]:
        raise ValueError("capacity evidence")
    level = c["start"]
    levels = [level]
    for event in order:
        level += c[event] * (-1 if event=="remove" else 1)
        levels.append(level)
    peak = max(levels)
    return {"levels":levels, "peak":peak, "fits":peak<=c["cap"]}

def retain(c):
    used, kept = 0, 0
    for day in reversed(c["days"]):
        if used+day>c["budget"]:
            break
        kept+=1
        used+=day
    return {"kept":kept, "used":used, "passes":kept>=c["required"]}

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    f=fixture()
    print(json.dumps(dict(writes=write(f["steady"]), rotation=rotate(f["rotation"]),
                          history=retain(f["retention"])), sort_keys=True))
