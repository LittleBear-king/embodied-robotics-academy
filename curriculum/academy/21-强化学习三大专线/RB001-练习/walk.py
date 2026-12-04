"""RB001/v1. Educational synthetic traces only. Python >=3.8, standard library."""
import argparse, csv, math, pathlib
from statistics import mean
VERSION = "RB001/v1"
N, DT = 101, .02
SCENES = ("nominal", "stand", "skate", "backward", "stale", "fall", "interrupted")
def make(scene, form):
    if scene not in SCENES or form not in ("duck","quad"): raise ValueError("unknown scenario")
    legs = ("L","R") if form=="duck" else ("FL","FR","HL","HR")
    for i in range(N):
        t=i*DT
        v={"stand":0.,"backward":-.1}.get(scene,.1)
        row=dict(version=VERSION, form=form, time_s=t, pose_stamp_s=t-(.12 if scene=="stale" and i>=55 else 0),
                 cmd_mps=0. if scene=="interrupted" and i>=60 else .1,
                 x_m=v*t, y_m=0., roll_rad=.9 if scene=="fall" and i==77 else 0.)
        for j,k in enumerate(legs):
            # Diagonal stance pairs in quad; analytic world-coordinate foot with
            # flat stance and continuous swing, synthesized without dynamics.
            offset=(0,1)[j] if form=="duck" else (0,1,1,0)[j]
            a=i+offset*10
            phase=a%20
            row["touch_"+k]=int(phase<10 or scene=="stand")
            row["foot_x_m_"+k]=(0. if scene=="stand" else (v*DT*20*(a//20+max(0,(phase-10)/10)-offset*.5)))
            if scene=="skate": row["foot_x_m_"+k]=v*t
        yield row
def score(rows):
    if len(rows)!=N: return {"verdict":"insufficient","reason":"length"}
    form=rows[0].get("form"); legs=("L","R") if form=="duck" else ("FL","FR","HL","HR")
    if form not in ("duck","quad") or any(r.get("version")!=VERSION or r.get("form")!=form for r in rows): return {"verdict":"insufficient","reason":"schema"}
    num=lambda r,k:float(r[k])
    ks=["time_s","pose_stamp_s","cmd_mps","x_m","y_m","roll_rad"]+["foot_x_m_"+k for k in legs]+["touch_"+k for k in legs]
    try:
        if any(not math.isfinite(num(r,k)) for r in rows for k in ks): return {"verdict":"insufficient","reason":"nonfinite"}
    except (ValueError,TypeError,KeyError):
        return {"verdict":"insufficient","reason":"schema"}
    if any(num(r,"touch_"+k) not in (0,1) for r in rows for k in legs):return {"verdict":"insufficient","reason":"contact_encoding"}
    if any(abs(num(r,"time_s")-i*DT)>1e-7 for i,r in enumerate(rows)):return {"verdict":"insufficient","reason":"clock"}
    if any(not -1e-7<=num(r,"time_s")-num(r,"pose_stamp_s")<=.04+1e-7 for r in rows):return {"verdict":"insufficient","reason":"pose_age"}
    if any(abs(num(r,"cmd_mps")-.1)>1e-7 for r in rows):return {"verdict":"not_applicable","reason":"command"}
    progress=num(rows[-1],"x_m")-num(rows[0],"x_m")
    lateral=max(abs(num(r,"y_m")-num(rows[0],"y_m")) for r in rows)
    peak=max(abs(num(r,"roll_rad")) for r in rows)
    land=[]; slip=[]
    for k in legs:
        c=[int(num(r,"touch_"+k)) for r in rows]
        land.append(sum(a==0 and b==1 for a,b in zip(c,c[1:])))
        slip.extend(abs(num(b,"foot_x_m_"+k)-num(a,"foot_x_m_"+k))/DT for i,(a,b) in enumerate(zip(rows,rows[1:])) if c[i] and c[i+1])
    rms=math.sqrt(mean((((num(b,"x_m")-num(a,"x_m"))/DT)-.1)**2 for a,b in zip(rows,rows[1:])))
    ok=bool(slip) and .16<=progress<=.24 and lateral<=.03 and peak<=.45 and min(land)>=3 and max(slip)<=.035 and rms<=.035
    return dict(verdict="pass" if ok else "fail", progress_m=round(progress,5), max_lateral_m=round(lateral,5), peak_roll_rad=round(peak,5), min_landings=min(land), peak_stance_x_mps=round(max(slip),5) if slip else None, vx_rms_error_mps=round(rms,5))
def main():
    p=argparse.ArgumentParser()
    subs=p.add_subparsers(dest="action",required=True)
    g=subs.add_parser("make");g.add_argument("folder",type=pathlib.Path)
    r=subs.add_parser("score");r.add_argument("file",type=pathlib.Path)
    a=p.parse_args()
    if a.action=="make":
        a.folder.mkdir(exist_ok=True,parents=True)
        for f in ("duck","quad"):
            for s in SCENES:
                rows=list(make(s,f)); dest=a.folder/(f+"_"+s+".csv")
                with dest.open("x",newline="") as fp:
                    w=csv.DictWriter(fp,rows[0].keys());w.writeheader();w.writerows(rows)
    else:
        with a.file.open(newline="") as fp: print(score(list(csv.DictReader(fp))))
if __name__=="__main__": main()
