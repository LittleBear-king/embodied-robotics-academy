from pathlib import Path
import json,sys
p=Path(sys.argv[1]) if len(sys.argv)==2 else Path(__file__).with_name("demo")
d=json.loads((p/"report.json").read_text())
s=d["script"]; r=d["results"]
if (s["fps"],s["frames"],s["cut"],s["feedback_age"])!=(4,40,20,2):
    raise SystemExit("time grid")
for i in range(40):
    if sum(a<=i<b for a,b,k in s["scenes"])!=1: raise SystemExit("window coverage")
W={"normal":[0]*12+[3]*4+[0]*4+[6]+[5]*3+[0]*16,
   "interrupt":[0]*12+[3]*4+[0]*24,
   "leaky":[0]*12+[3]*4+[0]*4+[6]+[0]*19,
   "stale":[None]*40}
for k,vals in W.items():
    if [z["frame"] for z in r[k]]!=list(range(40)) or [z["mouth"] for z in r[k]]!=vals:
        raise SystemExit("frame replay: "+k)
    if any(z["sealed"] and z["mouth"]!=0 for z in r[k]): raise SystemExit("mutual exclusion")
if [z["receipt"] for z in r["interrupt"][20:22]]!=["stale-refused"]*2:
    raise SystemExit("fence")
if [z["receipt"] for z in r["leaky"][20:22]]!=["wrongly-accepted","stale-refused"]:
    raise SystemExit("bad comparator")
if [i for i,(a,b) in enumerate(zip(r["interrupt"],r["leaky"])) if a!=b]!=[20]:
    raise SystemExit("extra counterexample difference")
if [i for i,z in enumerate(r["normal"]) if z["sealed"]]!=[16,17,18,19]:
    raise SystemExit("expected seal span")
if (s["marker"],s["intended_release"])!=(17,20):
    raise SystemExit("script marker")
if not (r["normal"][:20]==r["interrupt"][:20]==r["leaky"][:20]):
    raise SystemExit("condition prefixes")
if [i for i,(a,b) in enumerate(zip(W["interrupt"],W["leaky"])) if a!=b]!=[20]:
    raise SystemExit("counterexample identity")
if [r["normal"][i]["pose"] for i in (0,4,8,24,32)]!=["2","4","6","6","0"]:
    raise SystemExit("entry")
if [r["interrupt"][i]["pose"] for i in range(20,25)]!=["6","9/2","3","3/2","0"]:
    raise SystemExit("rollback")
if any(z["state"]!="await-input" or z["pose"] is not None for z in r["stale"]):
    raise SystemExit("stale gate")
for k in ("interrupt","leaky"):
    if [z["generation"] for z in r[k]]!=[1]*20+[2]*20 or r[k][-1]["state"]!="neutral":
        raise SystemExit("generations")
if [i for i,z in enumerate(r["normal"]) if z["blink"]]!=[9,10] or sum(z["blink"] for z in r["normal"])!=8:
    raise SystemExit("blink")
v=p/"contrast.y4m"
if v.exists():
    tag,buf=v.read_bytes().split(b"\n",1)
    stride=2304+6
    if tag!=b"YUV4MPEG2 W96 H24 F4:1 Ip A1:1 Cmono" or len(buf)!=40*stride:
        raise SystemExit("y4m envelope")
    for i in range(40):
        f=buf[i*stride:(i+1)*stride]
        if f[:6]!=b"FRAME\n": raise SystemExit("frame tag")
        for x,k in ((1,"normal"),(33,"interrupt"),(65,"leaky")):
            for y,col,b in ((2,"mouth",200),(6,"blink",140),(10,"gaze",175),(14,"generation",220)):
                if sum(v==b for v in f[6+y*96+x:6+y*96+x+28])!=2*r[k][i][col]:
                    raise SystemExit("frame semantics")
print("PASS BF060: 40 slots in 4 replays, boundary counterexample, optional 40-frame video")
