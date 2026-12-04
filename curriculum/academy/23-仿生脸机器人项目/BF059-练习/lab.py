"""Offline channel arbitration for toy expression vectors; no live output."""
from pathlib import Path
import itertools,json,sys

def build():
    base=dict(generation="g1",eye=3,affect_eye=1,mouth=4,corner=2,
              speech="seal",speech_open=0)
    cases={
      "seal_with_blink":{},"open_with_blink":{"speech":"open","speech_open":5},
      "silent_present":{"speech":"idle"},"declared_zero":{"speech":"idle","mouth":0},
      "unknown_speech":{"speech":None},"old":{"generation":"g0"},
      "internal_conflict":{"speech_open":4},
      "invalid_mode":{"speech":"open","speech_open":0},
      "open_upper":{"speech":"open","speech_open":12,"corner":9},
      "eye_lower":{"eye":0,"affect_eye":-2},
      "missing_eye":{"eye":None},"corner_debt":{"corner":-7},
      "no_blink_with_seal":{"eye":0,"affect_eye":1},
      "forbidden_idle_value":{"speech":"idle","speech_open":7},
      "gap_coupling":{"speech":"idle","mouth":7,"corner":4},
    }
    return {k:{**base,**v} for k,v in cases.items()}

def clip(x,a,b):return min(b,max(a,x))
def mix(r):
    eye=None if r["eye"] is None else clip(r["eye"]+r["affect_eye"],0,4)
    if r["eye"] is not None and r["eye"]>=3: eye=4
    naive_open=clip(r["speech_open"]+r["mouth"],0,8)
    naive_seal=(r["speech"]=="seal")
    raw_c=r["corner"]
    reasons=[]
    if r["generation"]!="g1": reasons.append("generation")
    if r["speech"] is None: reasons.append("missing-speech")
    if (r["speech"] in ("seal","idle") and r["speech_open"]!=0 or
        r["speech"]=="open" and r["speech_open"]<=0):
        reasons.append("contradictory-speech")
    out=dict(eye=eye,aperture=None,seal=None,corner=None,owner=None,
             labels=reasons,naive_conflict=naive_seal and naive_open>0)
    if reasons:return out
    if r["speech"]=="seal":
        gap,seal,corner,owner=0,True,clip(raw_c,-1,1),"speech-seal"
        if r["mouth"]!=0: reasons.append("expression-gap-suppressed")
    elif r["speech"]=="open":
        gap,seal,owner=clip(r["speech_open"],1,8),False,"speech-open"
        corner=clip(raw_c,-3,3)
        if r["mouth"]!=0: reasons.append("expression-gap-suppressed")
        if gap!=r["speech_open"]: reasons.append("speech-clipped")
    else:
        gap,seal,owner=clip(r["mouth"],0,8),False,"expression"
        # Synthetic combined occupancy budget: opening plus corner magnitude <= 8.
        corner=clip(raw_c,-min(3,8-gap),min(3,8-gap))
        if gap!=r["mouth"]: reasons.append("expression-clipped")
    if corner!=raw_c: reasons.append("corner-limited")
    out.update(aperture=gap,seal=seal,corner=corner,owner=owner)
    return out

def exhaustive():
    n=bad=valid=0
    for mode,s,m,c in itertools.product((None,"idle","seal","open"),(-1,0,1,9),(-4,0,3,9),(-6,-1,0,5)):
        r=dict(generation="g1",eye=3,affect_eye=1,speech=mode,speech_open=s,mouth=m,corner=c)
        v=mix(r); n+=1; bad+=v["naive_conflict"]
        if v["aperture"] is not None:
            valid+=1
            if v["seal"] and v["aperture"]: raise SystemExit("mutual exclusion violated")
    return dict(total=n,admitted=valid,naive_conflicts=bad)

def main():
    b=build()
    obj=dict(raw=b,results={k:mix(v) for k,v in b.items()},exhaustive=exhaustive())
    data=json.dumps(obj,sort_keys=True,indent=2)+"\n"
    if len(sys.argv)==1: print(data,end="")
    elif len(sys.argv)==3 and sys.argv[1]=="--new-dir":
        p=Path(sys.argv[2]);p.mkdir();(p/"report.json").write_text(data,encoding="utf8")
    else: raise SystemExit("usage: lab.py [--new-dir NEW_PATH]")
if __name__=="__main__":main()
