from argparse import ArgumentParser
from fractions import Fraction as F
from pathlib import Path
import csv
import json
import sys

WIDTH, HEIGHT=15,9
CENTER=tuple((x,y) for y in (3,4,5) for x in range(4,11))
SUPPORT=tuple((x,y) for y in (2,6) for x in range(4,11))
GAP=tuple((x,4) for x in range(4,11))
CASES=(
    ("open-dark",True,F(1,10),0,False),
    ("open-nominal",True,F(1),0,False),
    ("open-bright",True,F(3,2),0,False),
    ("open-high",True,F(2),0,False),
    ("open-clipped",True,F(3),0,False),
    ("closed-dark",False,F(1,10),0,False),
    ("closed-nominal",False,F(1),0,False),
    ("closed-bright",False,F(3,2),0,False),
    ("closed-high",False,F(2),0,False),
    ("closed-clipped",False,F(3),0,False),
    ("open-local-glint",True,F(1),3,False),
    ("open-one-glint",True,F(1),1,False),
    ("open-masked",True,F(1),0,True),
    ("closed-masked",False,F(1),0,True),
)


def make(is_open,gain,glint,missing):
    source=[[120]*WIDTH for _ in range(HEIGHT)]
    for x,y in CENTER+SUPPORT:
        source[y][x]=150
    for x,y in GAP:
        source[y][x]=90 if is_open else 150
    encoded=[[min(255,int(gain*p)) for p in row] for row in source]
    for x,y in GAP[:glint]:
        encoded[y][x]=255
    if missing:
        encoded[4][7]=None
    return encoded


def read(image):
    core=[image[y][x] for x,y in GAP]
    surrounding=[image[y][x] for x,y in SUPPORT]
    if None in core+surrounding:
        return "unknown","unknown","missing-roi",None,None,None
    support_mean=F(sum(surrounding),len(surrounding))
    gap_mean=F(sum(core),len(core))
    contrast=support_mean-gap_mean
    clip_gap=F(core.count(255),len(core))
    clip_support=F(surrounding.count(255),len(surrounding))
    naive="open" if contrast>=20 else "closed"
    reasons=[]
    if clip_gap>F(1,4): reasons.append("clipped-gap")
    if clip_support>F(1,4): reasons.append("clipped-support")
    if support_mean<40: reasons.append("dark-support")
    return naive,"unknown" if reasons else naive,"+".join(reasons) or "none",contrast,clip_gap,clip_support


def svg(images):
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="670" height="294" viewBox="0 0 670 294">',
         '<rect width="670" height="294" fill="#f2f2f4"/>']
    for i,key in enumerate(("open-nominal","open-high","open-clipped","closed-nominal",
                            "open-local-glint","open-masked")):
        cx,cy=18+(i%3)*220,16+(i//3)*139
        out.append(f'<text x="{cx}" y="{cy+13}">{key}</text>')
        for y,row in enumerate(images[key]):
            for x,value in enumerate(row):
                k="#b45816" if value is None else f"rgb({value},{value},{value})"
                out.append(f'<rect x="{cx+9*x}" y="{cy+24+9*y}" width="9" height="9" fill="{k}"/>')
        out.append(f'<rect x="{cx+36}" y="{cy+51}" width="63" height="27" fill="none" stroke="#2993ce"/>')
    return "\n".join(out+['</svg>',''])


def main():
    p=ArgumentParser()
    p.add_argument("--new-dir",type=Path)
    d=p.parse_args().new_dir
    rows=[]
    immutable={}
    for name,gold,gain,glint,missing in CASES:
        image=make(gold,gain,glint,missing)
        immutable[name]=image
        rows.append((name,"open" if gold else "closed",gain,glint,missing,*read(image)))
    by={r[0]:r for r in rows}
    expected={
     "open-dark":("closed","unknown","dark-support"),
     "open-nominal":("open","open","none"),
     "open-bright":("open","open","none"),
     "open-high":("open","unknown","clipped-support"),
     "open-clipped":("closed","unknown","clipped-gap+clipped-support"),
     "closed-dark":("closed","unknown","dark-support"),
     "closed-nominal":("closed","closed","none"),
     "closed-bright":("closed","closed","none"),
     "closed-high":("closed","unknown","clipped-gap+clipped-support"),
     "closed-clipped":("closed","unknown","clipped-gap+clipped-support"),
     "open-local-glint":("closed","unknown","clipped-gap"),
     "open-one-glint":("open","open","none"),
     "open-masked":("unknown","unknown","missing-roi"),
     "closed-masked":("unknown","unknown","missing-roi"),
    }
    if any(r[5:8]!=expected[r[0]] for r in rows):
        raise RuntimeError(rows)
    # Both clipped worlds are exactly the same encoded array.
    if immutable["open-clipped"]!=immutable["closed-clipped"]:
        raise RuntimeError("clipped ambiguity witness missing")
    stats=[]
    for idx,name in ((5,"contrast-only"),(6,"quality-gated")):
        emitted=sum(r[idx]!="unknown" for r in rows)
        false=sum(r[idx]!="unknown" and r[idx]!=r[1] for r in rows)
        false_closed=sum(r[1]=="open" and r[idx]=="closed" for r in rows)
        stats.append((name,len(rows),emitted,false,false_closed,len(rows)-emitted))
    if stats!=[("contrast-only",14,12,3,3,2),("quality-gated",14,5,0,0,9)]:
        raise RuntimeError(stats)
    h=("case","truth","gain","glint_pixels","has_missing","contrast_only","qualified",
       "reason","contrast","gap_clipped_fraction","support_clipped_fraction")
    sh=("method","total","reported","wrong","false_closed","unknown")
    encode=lambda r:tuple("unknown" if x is None else x for x in r)
    if d is not None:
        d.mkdir()
        for name,head,data in (("checks.csv",h,list(map(encode,rows))),
                               ("summary.csv",sh,stats)):
            with (d/name).open("x",encoding="utf-8",newline="") as f:
                csv.writer(f,lineterminator="\n").writerows([head,*data])
        with (d/"pixels.json").open("x",encoding="ascii") as f:
            json.dump(immutable,f,sort_keys=True,separators=(",",":"))
            f.write("\n")
        with (d/"exposure.svg").open("x",encoding="utf-8") as f:
            f.write(svg(immutable))
    csv.writer(sys.stdout,lineterminator="\n").writerows([sh,*stats])


if __name__=="__main__":
    main()
