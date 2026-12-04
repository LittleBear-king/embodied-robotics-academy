from pathlib import Path
import itertools,json,sys
p=Path(sys.argv[1]) if len(sys.argv)==2 else Path(__file__).with_name("demo")/"report.json"
r=json.loads(p.read_text());raw=r["raw"];d=r["result"]
reject={"swapped":"orientation","same":"coincident","collinear":"plane-condition",
        "near_collinear":"plane-condition","missing_up":"up-witness","bad_namespace":"namespace"}
ok={"base","view_only","tilted_view","translated","offset_plane","no_camera","collapsed_camera","rotated"}
if set(d)!=set(raw) or set(d)!=ok|set(reject): raise SystemExit("cases")
for k,why in reject.items():
    if d[k]!=dict(status="unknown",reason=why,base=None,local=None,view=None):raise SystemExit("reject: "+k)
for k in ok:
    z=d[k]
    if z["status"]!="base-ready" or z["local"]!=[5,2,4]:raise SystemExit("local: "+k)
    o=z["base"]["origin"];w=z["base"]["axes"]
    if o!=raw[k]["origin"]:raise SystemExit("origin: "+k)
    for i,j in itertools.product(range(3),repeat=2):
        if sum(a*b for a,b in zip(w[i],w[j]))!=int(i==j):raise SystemExit("orthogonality")
    if [o[i]+sum(w[j][i]*z["local"][j] for j in range(3)) for i in range(3)]!=raw[k]["point"]:
        raise SystemExit("world reconstruction: "+k)
    if z["view"] is not None:
        q=z["view"]
        if q["look_at"]!=raw[k]["look_at"] or [a-b for a,b in zip(q["eye"],q["look_at"])]!=raw[k]["camera_offset"]:
            raise SystemExit("view geometry")
if d["base"]["base"]!=dict(origin=[10,20,30],axes=[[0,1,0],[-1,0,0],[0,0,1]]):raise SystemExit("frame convention")
if d["rotated"]["base"]["axes"]!=[[-1,0,0],[0,-1,0],[0,0,1]]:raise SystemExit("rotated convention")
for k in ("view_only","tilted_view","no_camera","collapsed_camera","offset_plane"):
    if d[k]["base"]!=d["base"]["base"]:raise SystemExit("look-at leaked into base: "+k)
if d["base"]["view"]["distance_squared"]!=169 or d["view_only"]["view"]["eye"]!=[8,13,39]:
    raise SystemExit("camera witnesses")
if any(d[k]["view"] is not None for k in ("no_camera","collapsed_camera")):raise SystemExit("missing camera")
print("PASS BF062: 14 synthetic configurations; right-handed basis, round trip and view independence")
