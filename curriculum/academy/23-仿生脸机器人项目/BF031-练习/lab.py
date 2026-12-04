"""Synthetic image, shaft-index note, and abstract raw count; no hardware I/O."""
import argparse
import csv
from dataclasses import dataclass, replace
from pathlib import Path

@dataclass(frozen=True)
class Witness:
    kind: str
    mount: str
    capture: str
    coordinate: str
    value: int

PHOTO=Witness("image","chalk-A","snapshot-2","frontal-datum",0)
MARK=Witness("mark","chalk-A","snapshot-2","engraving-index",3)
COUNT=Witness("count","chalk-A","snapshot-2","unsigned-toy-tick",600)
ROWS={
 "coherent":(PHOTO,MARK,COUNT),
 "nominal-count-only":(replace(PHOTO,value=4),MARK,replace(COUNT,value=512)),
 "no-photo":(MARK,COUNT),
 "wrong-mount":(PHOTO,MARK,replace(COUNT,mount="chalk-B")),
 "wrong-capture":(PHOTO,MARK,replace(COUNT,capture="snapshot-1")),
 "mirrored-image":(replace(PHOTO,coordinate="mirrored-frontal"),MARK,COUNT),
 "duplicate-mark":(PHOTO,MARK,COUNT,MARK),
 "conflicted-mark":(PHOTO,MARK,COUNT,replace(MARK,value=4)),
 "different-mark":(PHOTO,replace(MARK,value=4),COUNT),
 "reserved-count":(PHOTO,MARK,replace(COUNT,value=1024)),
 "outside-band":(replace(PHOTO,value=-2),MARK,COUNT),
 "edge":(replace(PHOTO,value=1),MARK,COUNT),
}

def inspect(rows):
    kinds={k:{r for r in rows if r.kind==k} for k in ("image","mark","count")}
    if any(not v for v in kinds.values()):
        return "missing",None,None
    if any(len(v)!=1 for v in kinds.values()):
        return "conflict",None,None
    p,m,c=(next(iter(kinds[k])) for k in kinds)
    if any((x.mount,x.capture)!=("chalk-A","snapshot-2") for x in (p,m,c)):
        return "identity",None,None
    if (p.coordinate,m.coordinate,c.coordinate)!=("frontal-datum","engraving-index","unsigned-toy-tick"):
        return "coordinate",None,None
    if not 0<=c.value<1024:
        return "count-domain",None,None
    if abs(p.value)>1:
        return "image-outside",p.value,c.value
    if m.value!=3:
        return "mark-mismatch",p.value,c.value
    return "paper-zero-witness",p.value,c.value

def image(offset):
    n=60+offset*5
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="120" height="80" viewBox="0 0 120 80">\n'
            '<rect width="120" height="80" fill="#eee"/>\n'
            '<path id="datum" d="M60 10V70" stroke="blue"/>\n'
            f'<path id="observed" d="M{n} 20V60" stroke="red"/>\n'
            '<circle cx="15" cy="20" r="3" fill="black"/>\n'
            '</svg>\n')

def export(d):
    d.mkdir(exist_ok=False)
    for name,header,rows in (
        ("evidence.csv",("case","kind","mount","capture","coordinate","value"),
         ((case,r.kind,r.mount,r.capture,r.coordinate,r.value) for case,rr in ROWS.items() for r in rr)),
        ("results.csv",("case","status","image_offset","witness_count","effects"),
         ((case,*inspect(rr),0) for case,rr in ROWS.items())),
    ):
        with (d/name).open("x",newline="") as f:
            w=csv.writer(f,lineterminator="\n");w.writerow(header);w.writerows(rows)
    for tag,offset in (("datum",0),("off-axis",4),("edge",1)):
        (d/(tag+".svg")).write_text(image(offset))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path)
    a=p.parse_args()
    if a.new_dir:
        export(a.new_dir)
    print("BF031: 12 synthetic comparison cases; no equipment or measurements.")
