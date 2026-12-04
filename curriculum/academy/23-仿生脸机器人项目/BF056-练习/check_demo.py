from pathlib import Path
import json,sys
p=Path(sys.argv[1]) if len(sys.argv)==2 else Path(__file__).with_name("demo")
d=json.loads((p/"report.json").read_text())
E={
"isolated":(8,0,[],[],None),"continuous":(6,2,[6,7],[6,7],None),
"missing_anchor":(6,None,[6,7],None,"anchor"),"wrong_anchor":(6,None,[6,7],None,"anchor"),
"masked_before":(None,None,[6,7],[6,7],"unbracketed"),
"not_sustained":(8,0,[6],[6],None),"late_shape":(9,-1,[],[],None),
"past_erased":(6,2,[],[],None),"only_subthreshold":(None,None,[],[],"no-confirmed-onset"),
}
if set(d["raw"])!=set(E) or set(d["result"])!=set(E): raise SystemExit("case keys")
for k,(on,lead,both,pre,why) in E.items():
    x=d["result"][k];r=d["raw"][k]
    if x!=dict(onset=on,lead=lead,overlap=both,pre_anchor_overlap=pre,reason=why): raise SystemExit("witness: "+k)
    cells=[set(i for i,v in enumerate(r[f]) if v is not None and v>=2) for f in ("p","q")]
    if cells[0]&cells[1]!=set(both): raise SystemExit("overlap: "+k)
    if on is not None and (on not in cells[1] or on+1 not in cells[1] or on-1 in cells[1]):
        raise SystemExit("bracket")
video=p/"contrast.y4m"
if video.exists():
    data=video.read_bytes()
    h,blob=data.split(b"\n",1)
    if h!=b"YUV4MPEG2 W64 H32 F4:1 Ip A1:1 Cmono" or len(blob)!=12*(2048+6):
        raise SystemExit("video envelope")
    for i in range(12):
        frame=blob[i*2054:(i+1)*2054]
        if not frame.startswith(b"FRAME\n"): raise SystemExit("frame boundary")
        z=frame[6:]
        for x,source in ((3,"isolated"),(36,"continuous")):
            r=d["raw"][source]
            if sum(z[7*64+x+j]==195 for j in range(20))!=20-3*r["q"][i]:
                raise SystemExit("mouth glyph")
            if sum(z[22*64+x+j]==120 for j in range(20))!=4*r["p"][i]:
                raise SystemExit("previous-gesture glyph")
            if (z[27*64+x]==235)!=(i>=r["anchor"]): raise SystemExit("anchor glyph")
        if sum(v==180 for v in z[:30])!=2*(i+1): raise SystemExit("index")
print("PASS BF056: 9 synthetic records; exact overlap and optional 12 video frames")
