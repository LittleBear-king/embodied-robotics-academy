import json,sys
from pathlib import Path
p=Path(sys.argv[1]) if len(sys.argv)==2 else Path(__file__).with_name("demo")/"report.json"
d=json.loads(p.read_text())
Y={
"humanless_baseline":(1,3,2,"in-band","reference-style",None),
"simultaneous":(1,1,0,"in-band","outside-style","relative-order"),
"head_first":(3,1,-2,"in-band","outside-style","relative-order"),
"eye_only":(1,None,None,"in-band","outside-style","no-confirmed-onset"),
"aim_error":(1,3,2,"off-band","reference-style",None),
"occluded_onset":(None,3,None,"in-band","unknown","missing-track"),
"occluded_tail":(1,3,2,"unknown","unknown","missing-track"),
"different_axes":(None,None,None,"unknown","unknown","qualification"),
"clock_unknown":(None,None,None,"unknown","unknown","qualification"),
"request_only":(None,None,None,"unknown","unknown","qualification"),
"eye_reversal":(4,3,-1,"in-band","outside-style","relative-order"),
"shared_tail_not_same":(1,3,2,"in-band","reference-style",None),
"negative_target":(1,3,2,"in-band","reference-style",None),
"one_hit":(3,3,0,"in-band","outside-style","relative-order"),
}
if set(d["raw"])!=set(Y) or set(d["results"])!=set(Y): raise SystemExit("case set")
keys=("eye_onset","head_onset","head_minus_eye","aim","pattern","reason")
for k,expected in Y.items():
    r,z=d["raw"][k],d["results"][k]
    if tuple(z[n] for n in keys)!=expected: raise SystemExit("witness: "+k)
    if expected[-1]=="qualification":
        if z["gaze"] is not None: raise SystemExit("unqualified projection")
        continue
    for i,g in enumerate(z["gaze"]):
        e,h=r["eye"][i],r["head"][i]
        if (g is None)!=(e is None or h is None) or (g is not None and g-h!=e):
            raise SystemExit("axis composition: "+k)
    for col,s in (("eye",expected[0]),("head",expected[1])):
        a=r[col]
        pick={i for i,v in enumerate(a) if v is not None and ((v>=2) if r["target"]>0 else (v<=-2))}
        pairs=sorted(pick & {i-1 for i in pick} & set(range(1,len(a))))
        trial=pairs[0] if pairs and None not in a[:pairs[0]] and pairs[0]-1 not in pick else None
        if s!=trial: raise SystemExit("onset independent: "+k)
    if len(z["gaze"])!=len(r["eye"]): raise SystemExit("shape")
print("PASS BF058: 14 synthetic cases, directions, onset witnesses and split decisions")
