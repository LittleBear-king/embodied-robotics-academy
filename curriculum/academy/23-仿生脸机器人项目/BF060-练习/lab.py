"""Ten-second inert storyboard; no equipment, playback or existing media."""
from pathlib import Path
from fractions import Fraction as F
import json,sys

def script():
    return dict(fps=4,frames=40,
        scenes=[[0,8,"entry"],[8,12,"smile"],[12,24,"speech"],
                [24,32,"return"],[32,40,"neutral"]],
        events=[[12,1,3],[16,1,0],[20,1,6],[21,1,5]],
        start_pose=2, target_pose=6, feedback_age=2,
        cut=20, reset_start=6, reset_end=0, marker=17, intended_release=20)

def replay(plan,kind):
    age=plan["feedback_age"] if kind!="stale" else 4
    valid=0<=age<=3
    cut=plan["cut"] if kind in ("interrupt","leaky") else None
    events={tick:(epoch,value) for tick,epoch,value in plan["events"]}
    generation=1
    mouth=0
    out=[]
    for i in range(plan["frames"]):
        scene=next(k for a,b,k in plan["scenes"] if a<=i<b)
        receipt=None
        if not valid:
            out.append(dict(frame=i,state="await-input",generation=0,pose=None,mouth=None,
                            sealed=None,blink=None,gaze=None,receipt=None))
            continue
        if cut is not None and i==cut:
            generation=2
            mouth=0
        if i in events:
            eid,amp=events[i]
            if eid==generation or kind=="leaky" and i==cut:
                mouth=amp
                receipt="accepted" if eid==generation else "wrongly-accepted"
            else:
                receipt="stale-refused"
        if cut is not None and i>=cut:
            scene="rollback" if i<cut+4 else "neutral"
            pose=F(max(0,cut+4-i),4)*plan["reset_start"]
            # Deliberate comparator defect: adoption at cutoff appears for one slot.
            if i!=cut or kind!="leaky":
                mouth=0
            blink=0
            gaze=0
        else:
            if scene=="entry":
                p=F(i,8);pose=plan["start_pose"]+(plan["target_pose"]-plan["start_pose"])*(3*p*p-2*p*p*p)
            elif scene in ("smile","speech"): pose=F(plan["target_pose"])
            elif scene=="return":
                pose=F(plan["target_pose"])*(32-i)/8
                mouth=0
            else:
                pose=F(0);mouth=0
            blink=4 if i in (9,10) else 0
            gaze=min(8,max(0,2*(i-7))) if i<24 else 0
        out.append(dict(frame=i,state=scene,generation=generation,pose=str(pose),
                        mouth=mouth,sealed=scene=="speech" and 16<=i<plan["intended_release"] and mouth==0,
                        blink=blink,gaze=gaze,receipt=receipt))
    return out

def video(obj):
    data=bytearray(b"YUV4MPEG2 W96 H24 F4:1 Ip A1:1 Cmono\n")
    for i in range(40):
        z=bytearray([16])*(96*24)
        for x,k in ((1,"normal"),(33,"interrupt"),(65,"leaky")):
            r=obj[k][i]
            for yy,v,gray in [(2,r["mouth"],200),(6,r["blink"],140),(10,r["gaze"],175),
                              (14,r["generation"],220),(18,r["frame"]%10+1,100)]:
                z[96*yy+x:96*yy+x+2*v]=bytes([gray])*(2*v)
        z[31::96]=bytes([90])*24
        z[63::96]=bytes([90])*24
        data+=b"FRAME\n"+z
    return data

def main():
    s=script()
    r={k:replay(s,k) for k in ("normal","interrupt","leaky","stale")}
    out=json.dumps(dict(script=s,results=r),sort_keys=True,indent=2)+"\n"
    if len(sys.argv)==1: print(out,end="")
    elif len(sys.argv) in (3,4) and sys.argv[1]=="--new-dir" and (len(sys.argv)==3 or sys.argv[3]=="--video"):
        p=Path(sys.argv[2]);p.mkdir()
        (p/"report.json").write_text(out,encoding="utf8")
        if len(sys.argv)==4:(p/"contrast.y4m").write_bytes(video(r))
    else: raise SystemExit("usage: lab.py [--new-dir NEW_DIR [--video]]")
if __name__=="__main__":main()
