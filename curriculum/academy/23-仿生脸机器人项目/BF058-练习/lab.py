"""Synthetic single-plane gaze ledger; no sensing, hardware or people."""
from pathlib import Path
import json,sys

def fixtures():
    base=dict(eye=[0,3,5,6,4,3,3,3],head=[0,0,0,2,4,5,5,5],
              target=8,scope="same-yaw",clock="shared",stage="observed")
    mods={"humanless_baseline":{},"simultaneous":{"eye":[0,3,5,4,3,3,3,3],
                                                 "head":[0,2,3,4,5,5,5,5]},
          "head_first":{"eye":[0,0,0,3,4,3,3,3],"head":[0,2,3,4,4,5,5,5]},
          "eye_only":{"eye":[0,3,5,8,8,8,8,8],"head":[0]*8},
          "aim_error":{"target":10},"occluded_onset":{"eye":[0,None,5,6,4,3,3,3]},
          "occluded_tail":{"head":[0,0,0,2,4,5,5,None]},
          "different_axes":{"scope":"world-eye"},"clock_unknown":{"clock":"arrival"},
          "request_only":{"stage":"desired"},"eye_reversal":{"eye":[0,-3,-5,-6,4,3,3,3]},
          "shared_tail_not_same":{"eye":[0,3,5,6,4,4,4,4]},
          "negative_target":{"target":-8,"eye":[-i for i in base["eye"]],
                             "head":[-i for i in base["head"]]},
          "one_hit":{"eye":[0,3,0,6,4,3,3,3]}}
    return {k:{**base,**v} for k,v in mods.items()}

def onset(x,sign):
    for i in range(1,len(x)-1):
        v=x[i:i+2]
        if all(j is not None and j*sign>=2 for j in v):
            if any(j is None for j in x[:i]) or x[i-1]*sign>=2: return None
            return i
    return None

def analyze(r):
    if (r["scope"],r["clock"],r["stage"])!=("same-yaw","shared","observed"):
        return dict(gaze=None,eye_onset=None,head_onset=None,head_minus_eye=None,
                    aim="unknown",pattern="unknown",reason="qualification")
    e,h,t=r["eye"],r["head"],r["target"]
    sign=1 if t>0 else -1
    o,p=onset(e,sign),onset(h,sign)
    g=[a+b if a is not None and b is not None else None for a,b in zip(e,h)]
    w=g[-3:]
    aim="unknown" if None in w else "in-band" if all(abs(x-t)<=1 for x in w) else "off-band"
    diff=None if o is None or p is None else p-o
    if None in e or None in h:
        mode,why="unknown","missing-track"
    elif diff is None:
        mode,why="outside-style","no-confirmed-onset"
    elif not 1<=diff<=2:
        mode,why="outside-style","relative-order"
    else:
        mode,why="reference-style",None
    return dict(gaze=g,eye_onset=o,head_onset=p,head_minus_eye=diff,aim=aim,pattern=mode,reason=why)

def main():
    r=fixtures()
    out=json.dumps(dict(raw=r,results={k:analyze(v) for k,v in r.items()}),sort_keys=True,indent=2)+"\n"
    if len(sys.argv)==1: print(out,end="")
    elif len(sys.argv)==3 and sys.argv[1]=="--new-dir":
        p=Path(sys.argv[2]);p.mkdir();(p/"report.json").write_text(out,encoding="utf8")
    else: raise SystemExit("usage: lab.py [--new-dir NEW_PATH]")
if __name__=="__main__": main()
