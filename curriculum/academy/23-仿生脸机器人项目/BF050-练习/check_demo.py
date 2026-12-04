import hashlib,itertools,json,sys
from pathlib import Path
p=Path(sys.argv[1]) if len(sys.argv)==2 else Path(__file__).with_name("demo")/"report.json"
x=json.loads(p.read_text())
states={"good":("accept",[]),"splice":("withhold",["identity"]),
        "setup":("withhold",["setup"]),"reference":("withhold",["reference"]),
        "attachment":("withhold",["attachment"]),"front_only":("withhold",["depth"]),
        "timing":("withhold",["time-evidence"]),"wrong_event":("withhold",["time-evidence"]),
        "wrong_end":("withhold",["windows"]),"eye_occluded":("withhold",["eye"]),
        "unlisted_baseline":("withhold",["frames"]),"overlap":("withhold",["split"]),
        "tamper":("withhold",["digest"]),"timing_budget":("fail",["timing-budget"]),
        "performance_fail":("fail",["geometry-budget"])}
if set(x["raw"])!=set(states) or set(x["report"])!=set(states): raise SystemExit("identities")
for k,(state,codes) in states.items():
    r=x["report"][k]
    a,h=x["raw"][k]
    if (r["status"],r["reasons"])!=(state,codes): raise SystemExit("gate: "+k)
    blob=json.JSONEncoder(sort_keys=True,separators=(",",":")).encode(a).encode()
    if (hashlib.sha256(blob).hexdigest()==h)!=(k!="tamper"): raise SystemExit("digest: "+k)
    if state=="withhold":
        if r["metrics"] is not None: raise SystemExit("released without evidence")
        continue
    f,c,m=a["clocks"]
    options=[y+z-t for t,y,z in itertools.product(*(range(q[0],q[1]+1) for q in (f,c,m)))]
    q=r["metrics"]
    expected={"good":(8,[12,20]),"performance_fail":(11,[12,20]),
              "timing_budget":(8,[22,30])}
    depth,interval=expected[k]
    if q!=dict(local=6,depth=depth,return_residual=0,delay=interval):
        raise SystemExit("metric: "+k)
    if [min(options),max(options)]!=interval: raise SystemExit("interval: "+k)
same=[x["report"][k]["naive"] for k in ("good","splice","front_only","wrong_end")]
if same!=[[6,8,0]]*4: raise SystemExit("false-positive control")
print("PASS BF050: 15 synthetic sessions; equal-number wrong-run witness; metrics independently checked")
