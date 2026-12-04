"""Synthetic sample-vector recordings; no microphone, audio playback, or real data."""
import argparse,csv
from fractions import Fraction
from pathlib import Path

S=(1,-1,1,-1,1,-1,1,-1)
F=(1,1,-1,-1,1,1,-1,-1)
G=(1,1,1,1,-1,-1,-1,-1)
R=(1,1,-1,-1,-1,-1,1,1)
CASES=(
 ("quiet",0,0,1,True,True),
 ("fan_only",2,0,1,True,True),
 ("gear_small",0,1,1,True,True),
 ("gear_large",0,3,1,True,True),
 ("combined_small",2,1,1,True,True),
 ("combined_large",2,3,1,True,True),
 ("room_shift",2,3,2,True,True),
 ("wrong_room_anchor",2,3,2,True,False),
 ("missing_ref",2,3,1,False,True),
 ("coherent_overlap",0,0,1,True,True),
)
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def energy(a): return Fraction(dot(a,a),len(a))
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--new-dir",type=Path); out=p.parse_args().new_dir
 rows,raw=[],[]
 for case,fan,gear,room,reference,matched in CASES:
    signal=tuple(4*x for x in S)
    noise=tuple(fan*f+gear*g+room*r + (s if case=="coherent_overlap" else 0) for s,f,g,r in zip(S,F,G,R))
    mix=tuple(s+n for s,n in zip(signal,noise))
    status="ready" if reference and matched else ("missing_ref" if not reference else "room_mismatch")
    residual=tuple(x-y for x,y in zip(mix,signal))
    q=energy(residual) if status=="ready" else None
    ratio=energy(signal)/q if q else None
    cross=Fraction(2*dot(signal,residual),8) if status=="ready" else None
    rows.append((case,status,energy(mix),q,ratio,cross))
    raw.extend((case,i,mix[i],signal[i] if reference else None,
                room*R[i] if matched else R[i]) for i in range(8))
 if [x[3] for x in rows]!=[1,5,2,10,6,14,17,None,None,2]: raise RuntimeError(rows)
 if [x[5] for x in rows]!=[0,0,0,0,0,0,0,None,None,8]: raise RuntimeError(rows)
 if out:
    out.mkdir()
    for name,h,data in (
      ("samples.csv","case,index,mix,reference,room_anchor",raw),
      ("summary.csv","case,status,mix_energy,residual_energy,energy_ratio,cross_term",rows),
    ):
      with (out/name).open("x",encoding="utf-8",newline="") as f:
       w=csv.writer(f,lineterminator="\n"); w.writerow(h.split(",")); w.writerows(data)
 print(f"{len(rows)} synthetic recordings; {len(raw)} sample rows; 8 qualified comparisons")
if __name__=="__main__": main()
