"""Synthetic times and geometrical cells only. Optional generated silent Y4M."""
from pathlib import Path
import json,sys

def fixtures():
    raw0=dict(anchor=8,kind="synthetic-target",p=[0]*12,q=[0]*8+[2,3,4,4])
    raw1=dict(anchor=8,kind="synthetic-target",p=[0,2,4,4,4,4,3,2,0,0,0,0],
              q=[0,0,0,0,0,1,2,3,4,4,4,4])
    mods={"isolated":raw0,"continuous":raw1}
    for key,kw in {
      "missing_anchor":{"anchor":None},"wrong_anchor":{"kind":"arrival"},
      "masked_before":{"q":[0,0,0,0,0,None,2,3,4,4,4,4]},
      "not_sustained":{"q":[0,0,0,0,0,0,2,1,2,3,4,4]},
      "late_shape":{"q":[0]*9+[2,3,4]},
      "past_erased":{"p":[0,2,4,4,4,4,0,0,0,0,0,0]},
      "only_subthreshold":{"q":[0,0,0,1,1,1,1,1,1,1,0,0]},
    }.items(): mods[key]={**raw1,**kw}
    return mods

def analyze(r):
    a,p,q=r["anchor"],r["p"],r["q"]
    both=[i for i,(x,y) in enumerate(zip(p,q)) if x is not None and y is not None and x>=2 and y>=2]
    out=dict(onset=None,lead=None,overlap=both,pre_anchor_overlap=None,reason=None)
    if a is not None and r["kind"]=="synthetic-target":
        out["pre_anchor_overlap"]=[i for i in both if i<a]
    onset=None
    for i in range(1,len(q)-1):
        if q[i] is not None and q[i+1] is not None and q[i]>=2 and q[i+1]>=2:
            if q[i-1] is None or q[i-1]>=2 or None in q[:i]:
                out["reason"]="unbracketed"
                return out
            onset=i
            break
    out["onset"]=onset
    if a is None or r["kind"]!="synthetic-target": out["reason"]="anchor"
    elif onset is None: out["reason"]="no-confirmed-onset"
    else: out["lead"]=a-onset
    return out

def encode_video(a,b):
    # 64 x 32 grayscale, every frame marked by an index bar, no audio.
    w,h=64,32
    out=bytearray(b"YUV4MPEG2 W64 H32 F4:1 Ip A1:1 Cmono\n")
    for i in range(12):
        pix=bytearray([16])*(w*h)
        def box(left,top,width,height,gray):
            for y in range(top,top+height):
                pix[y*w+left:y*w+left+width]=bytes([gray])*width
        box(31,0,2,h,88)
        box(0,0,2*(i+1),2,180)
        for x,r in ((3,a),(36,b)):
            p,q=r["p"][i],r["q"][i]
            # Independent previous-gesture bar and current rectangular mouth glyph.
            if p: box(x,22,4*p,2,120)
            if q is not None:
                mw=20-3*q
                box(x+(20-mw)//2,7,mw,3+q,195)
            if i>=8: box(x,27,20,2,235)
        out+=b"FRAME\n"+pix
    return out

def main():
    r=fixtures()
    out=json.dumps(dict(raw=r,result={n:analyze(v) for n,v in r.items()}),sort_keys=True,indent=2)+"\n"
    if len(sys.argv)==1: print(out,end="")
    elif len(sys.argv) in (3,4) and sys.argv[1]=="--new-dir" and (len(sys.argv)==3 or sys.argv[3]=="--video"):
        p=Path(sys.argv[2]);p.mkdir()
        (p/"report.json").write_text(out,encoding="utf8")
        if len(sys.argv)==4: (p/"contrast.y4m").write_bytes(encode_video(r["isolated"],r["continuous"]))
    else: raise SystemExit("usage: lab.py [--new-dir NEW_DIR [--video]]")
if __name__=="__main__": main()
