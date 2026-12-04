"""Synthetic pulse and closed/released labels only; no real input."""
from pathlib import Path
import json,struct,sys,wave

def fixtures():
    a=dict(pulse=106,frames=[[109,"closed"],[113,"closed"],[117,"released"],[121,"released"]],
           anchor="mapped-capture",audio_delay=[4,6],video_delay=[9,11],
           audio_event="R1",video_event="R1",arrival=[123,170])
    mods={"base":{},"queue_only":{"arrival":[170,250]},
          "unknown_audio_delay":{"audio_delay":None},"unknown_video_delay":{"video_delay":None},
          "wrong_event":{"video_event":"R2"},"wrong_clock":{"anchor":"arrival"},
          "masked_closed":{"frames":[[109,"closed"],[113,None],[117,"released"]]},
          "never_released":{"frames":[[109,"closed"],[113,"closed"],[117,None]]},
          "bad_delay":{"audio_delay":[6,4]},
          "positive":{"video_delay":[0,1]},"negative":{"video_delay":[20,22]},
          "asset_offset":{"pulse":109}}
    return {k:{**a,**v} for k,v in mods.items()}

def difference(a,b): return [a[0]-b[1],a[1]-b[0]]

def evaluate(r):
    s=r["pulse"]
    audio=[s,s+1]
    visual=None
    old=None
    for t,state in r["frames"]:
        if state=="closed": old=t
        elif state=="released" and old is not None:
            visual=[old,t]
            break
    result=dict(audio_record=audio,visual_record=visual,record_difference=None,
                corrected=None,disposition="unknown",reason=None)
    if r["audio_event"]!=r["video_event"]: result["reason"]="identity"
    elif r["anchor"]!="mapped-capture": result["reason"]="clock"
    elif visual is None: result["reason"]="release"
    else:
        result["record_difference"]=difference(visual,audio)
        da,dv=r["audio_delay"],r["video_delay"]
        if da is None or dv is None: result["reason"]="delay-unverified"
        elif any(q[0]<0 or q[1]<q[0] for q in (da,dv)):
            result["reason"]="delay-invalid"
        else:
            result["corrected"]=difference(difference(visual,dv),difference(audio,da))
            lo,hi=result["corrected"]
            result["disposition"]="later" if lo>0 else "earlier" if hi<0 else "includes-zero"
    return result

def main():
    r=fixtures()
    t=json.dumps(dict(raw=r,result={k:evaluate(v) for k,v in r.items()}),sort_keys=True,indent=2)+"\n"
    if len(sys.argv)==1: print(t,end="")
    elif len(sys.argv)==3 and sys.argv[1]=="--new-dir":
        p=Path(sys.argv[2]);p.mkdir(); (p/"report.json").write_text(t,encoding="utf8")
        samples=[0]*144
        samples[r["base"]["pulse"]]=18000
        with wave.open(str(p/"marker.wav"),"wb") as f:
            f.setparams((1,2,1000,0,"NONE","not compressed"))
            f.writeframes(struct.pack("<144h",*samples))
    else: raise SystemExit("usage: lab.py [--new-dir NEW_PATH]")
if __name__=="__main__": main()
