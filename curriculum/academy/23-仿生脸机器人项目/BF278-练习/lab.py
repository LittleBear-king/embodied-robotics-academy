"""Synthetic two-channel fault replay; no processes, clocks, I/O devices or network."""
import argparse
import csv
from pathlib import Path

# A message is (channel, epoch, sequence, value).
def m(c,e,s,v):
    return c,e,s,v

def stream(case,t):
    things=[]
    if not(case=="gaze_missing" and t>=4):
        things.append(m("gaze",1,t,100+t))
    if case=="gaze_missing" and t==7:
        things.append(m("gaze",1,3,999))
    if t in (0,2) or (case=="healthy" and t in (4,6,8,10)):
        things.append(m("speech",1,t,10+t))
    if case=="duplicate" and t==4:
        things.append(m("speech",1,2,99))
    if case in ("restart","restart_without_auth") and t==7:
        things.append(m("speech",2,0,27))
    if case=="restart" and t==8:
        things.extend((m("speech",1,99,88),m("speech",2,1,28)))
    if case=="old_after_expiry" and t==6:
        things.append(m("speech",1,99,88))
    if case=="wrong_gaze_epoch" and t==5:
        things.append(m("gaze",2,99,666))
    return things

def run(case):
    speech_epoch=1
    current={}
    high_water={}
    fenced=False
    last_mouth=None
    for t in range(11):
        outcomes=[]
        # Timeout before processing a current tick. Expires at age 3.
        if "speech" in current and t-current["speech"][1]>=3:
            del current["speech"]
            fenced=True
            outcomes.append("speech_expired")
        if "gaze" in current and t-current["gaze"][1]>=3:
            del current["gaze"]
            outcomes.append("gaze_expired")
        if case=="restart" and t==7:
            speech_epoch=2
            fenced=False
            current.pop("speech",None)
            outcomes.append("speech_epoch_2_authorized")
        for c,e,s,v in stream(case,t):
            if e!=(speech_epoch if c=="speech" else 1):
                outcomes.append(c+"_wrong_epoch")
            elif c=="speech" and fenced:
                outcomes.append("speech_fenced")
            elif (c,e) in high_water and s<=high_water[c,e]:
                outcomes.append(c+"_old_or_duplicate")
            else:
                high_water[c,e]=s
                current[c]=(s,t,v)
                outcomes.append(c+"_accepted")
        gaze=current["gaze"][2] if "gaze" in current else None
        mouth=current["speech"][2] if "speech" in current else 0
        mode="speech_target" if "speech" in current else "neutral_target"
        global_stop=gaze if "speech" in current else None
        if "speech" in current:
            last_mouth=mouth
        frozen_mouth=last_mouth
        yield (case,t,speech_epoch,mode,mouth,gaze,global_stop,frozen_mouth,";".join(outcomes))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path)
    out=p.parse_args().new_dir
    cases=("healthy","detached","duplicate","old_after_expiry","restart","restart_without_auth",
           "gaze_missing","wrong_gaze_epoch")
    trace=[r for case in cases for r in run(case)]
    expected={
       "healthy": [10,10,12,12,14,14,16,16,18,18,20],
       "restart": [10,10,12,12,12,0,0,27,28,28,28],
    }
    for c in cases:
        group=[r for r in trace if r[0]==c]
        if [r[4] for r in group]!=expected.get(c,[10,10,12,12,12,0,0,0,0,0,0]):
            raise RuntimeError(c)
        if [r[5] for r in group]!=([100,101,102,103,103,103,None,None,None,None,None]
                                   if c=="gaze_missing" else list(range(100,111))):
            raise RuntimeError(c)
    if out:
        out.mkdir()
        with (out / "trace.csv").open("x",encoding="utf-8",newline="") as f:
            w=csv.writer(f,lineterminator="\n")
            w.writerow("case,tick,speech_epoch,mouth_mode,mouth_target,gaze_target,blind_global_stop_gaze,blind_hold_mouth,events".split(","))
            w.writerows(trace)
        with (out / "inputs.csv").open("x",encoding="utf-8",newline="") as f:
            w=csv.writer(f,lineterminator="\n")
            w.writerow(("case","tick","index","channel","epoch","sequence","value"))
            for case in cases:
                for t in range(11):
                    offset=0
                    if case=="restart" and t==7:
                        w.writerow((case,t,0,"authorize_speech",2,"",""))
                        offset=1
                    for i,item in enumerate(stream(case,t),offset):
                        w.writerow((case,t,i,*item))
    print(f"{len(cases)} synthetic scenarios; {len(trace)} virtual ticks; "
          f"{sum('speech_expired' in r[-1] for r in trace)} speech expiry events")
if __name__=="__main__":
    main()
