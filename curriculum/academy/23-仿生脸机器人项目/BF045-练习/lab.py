"""Pure synthetic timing intervals; no interface access."""
import json
import sys
from pathlib import Path

def cases():
    common = dict(fb=[99,101], cam=[110,114], tx=[3,5], fc="s1",
                  cc="s1", eid="rise/7", seen="rise/7", arrival=160,
                  fkind="sample", ckind="exposure-bracket")
    changes = {
        "clean": {}, "queue": {"arrival":180},
        "reverse":{"cam":[95,96],"tx":[0,1]},
        "ambiguous":{"cam":[100,103],"tx":[-1,1]},
        "zero-edge":{"cam":[102,104],"tx":[-1,1]},
        "other-event":{"seen":"rise/8"}, "restart":{"cc":"s2"},
        "missing-map":{"tx":None}, "missing-image":{"cam":None},
        "wrong-stage":{"fkind":"received"}, "bad-bracket":{"cam":[114,110]},
        "timestamp-only":{"ckind":"dequeue"}, "shifted-origin":{"cam":[120,124],"tx":[-7,-5]},
    }
    return {k:{**common, **v} for k,v in changes.items()}

def reduce(r):
    def unknown(reason):
        return dict(state="unknown", interval=None, reason=reason)
    if r["eid"] != r["seen"]:
        return unknown("identity")
    if r["fc"] != r["cc"]:
        return unknown("epoch")
    if (r["fkind"],r["ckind"]) != ("sample","exposure-bracket"):
        return unknown("stage")
    f,c,m = (r[k] for k in ("fb","cam","tx"))
    if any(a is None for a in (f,c,m)):
        return unknown("missing")
    if any(len(a)!=2 or any(type(x)!=int for x in a) or a[0]>a[1] for a in (f,c,m)):
        return unknown("interval")
    lo,hi = c[0]+m[0]-f[1], c[1]+m[1]-f[0]
    return dict(state="later" if lo>0 else "earlier" if hi<0 else "includes-zero",
                interval=[lo,hi], reason=None)

def main():
    raw=cases()
    payload = {"raw":raw, "result":{k:reduce(r) for k,r in raw.items()}}
    txt=json.dumps(payload,sort_keys=True,indent=2)+"\n"
    if len(sys.argv)==1:
        print(txt,end="")
    elif len(sys.argv)==3 and sys.argv[1]=="--new-dir":
        p=Path(sys.argv[2])
        p.mkdir()
        (p/"report.json").write_text(txt,encoding="utf-8")
    else:
        raise SystemExit("usage: lab.py [--new-dir NEW_PATH]")
if __name__=="__main__":
    main()
