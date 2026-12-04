import argparse
from fractions import Fraction as F
import json
from pathlib import Path

G1=(2,5,8)
G2=(8,5,2)
BASE="G1"

def evaluate(shape,pattern,light,readout):
    raw=[F(v)*F(light)*F(readout) for v in pattern]
    y=[max(0,min(10,x)) for x in raw]
    maxima=[i for i,x in enumerate(y,1) if x==max(y)]
    if shape is None:
        scope="geometry_unknown"
    elif shape!=BASE:
        scope="geometry_changed"
    elif readout!="1":
        scope="readout_changed"
    elif light=="1":
        scope="reference"
    else:
        scope="illumination_only"
    return dict(geometry=shape,light=light,readout=readout,scope=scope,
                preclip=list(map(str,raw)),output=list(map(str,y)),
                max_cells=maxima,unique_peak=maxima[0] if len(maxima)==1 else None,
                clipped=[i for i,x in enumerate(raw,1) if x>10],
                at_high=[i for i,x in enumerate(y,1) if x==10],
                over_threshold=sum(x>=6 for x in y),
                mean=str(sum(y,F())/len(y)),signature=list(map(str,sorted(y))))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    dest=p.parse_args().new_dir
    scenarios={
        "base":("G1",G1,"1","1"),
        "light":("G1",G1,"2","1"),
        "readout":("G1",G1,"1","2"),
        "geometry":("G2",G2,"1","1"),
        "missing_geometry":(None,G1,"2","1"),
        "offset_product":("G1",G1,"1/2","2"),
    }
    report={k:evaluate(*v) for k,v in scenarios.items()}
    dest.mkdir()
    (dest/"report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
