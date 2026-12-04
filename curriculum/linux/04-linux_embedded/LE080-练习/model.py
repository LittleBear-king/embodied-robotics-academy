import json
from pathlib import Path

def bounds(vals):
    if vals is None:
        return None
    if not isinstance(vals,list) or len(vals)!=2 or any(type(x) is not int or x<0 for x in vals) or vals[0]>vals[1]:
        raise ValueError("bounds")
    return vals

def envelope(s,d):
    s,d=bounds(s),bounds(d)
    if s is None or d is None:
        return None,"unknown"
    lo,hi=s[0]-d[1],s[1]-d[0]
    return [lo,hi],("fits-paper" if lo>=0 else ("fails-paper" if hi<0 else "undecided-paper"))

def dashboard(f):
    seen=set()
    rows={}
    hard=[]
    for r in f["rows"]:
        k=r["id"]
        if (not isinstance(k,str) or not k or k in seen or type(r["required"]) is not bool
            or any(not isinstance(r[v],str) or not r[v] for v in ("unit","window"))):
            raise ValueError("row")
        seen.add(k)
        margin,status=(None,"mis-scoped") if r["context"]!=f["context"] else envelope(r["supply"],r["demand"])
        rows[k]=dict(margin=margin,state=status,unit=r["unit"],window=r["window"],
                     required=r["required"],board="not-tested")
        if r["required"]:
            hard.append(status)
    verdict=("fails-paper" if "fails-paper" in hard else
             ("fits-paper" if hard and all(x=="fits-paper" for x in hard) else "undecided-paper"))
    return dict(rows=rows,paper_verdict=verdict,board_gate="not-tested")

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    print(json.dumps(dashboard(fixture()),sort_keys=True))
