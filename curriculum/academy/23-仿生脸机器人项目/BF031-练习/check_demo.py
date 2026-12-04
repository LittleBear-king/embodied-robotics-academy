"""Separate answer key and SVG geometry check; no importer from the generator."""
import csv
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

P=("image","chalk-A","snapshot-2","frontal-datum","0")
M=("mark","chalk-A","snapshot-2","engraving-index","3")
C=("count","chalk-A","snapshot-2","unsigned-toy-tick","600")
def swap(row,i,new):
    return (*row[:i],new,*row[i+1:])
SPECS={
 "coherent":([P,M,C],("paper-zero-witness","0","600")),
 "nominal-count-only":([swap(P,4,"4"),M,swap(C,4,"512")],("image-outside","4","512")),
 "no-photo":([M,C],("missing","","")),
 "wrong-mount":([P,M,swap(C,1,"chalk-B")],("identity","","")),
 "wrong-capture":([P,M,swap(C,2,"snapshot-1")],("identity","","")),
 "mirrored-image":([swap(P,3,"mirrored-frontal"),M,C],("coordinate","","")),
 "duplicate-mark":([P,M,C,M],("paper-zero-witness","0","600")),
 "conflicted-mark":([P,M,C,swap(M,4,"4")],("conflict","","")),
 "different-mark":([P,swap(M,4,"4"),C],("mark-mismatch","0","600")),
 "reserved-count":([P,M,swap(C,4,"1024")],("count-domain","","")),
 "outside-band":([swap(P,4,"-2"),M,C],("image-outside","-2","600")),
 "edge":([swap(P,4,"1"),M,C],("paper-zero-witness","1","600")),
}
def require(ok,reason):
    if not ok: raise ValueError(reason)

def check(d):
    def read(name):
        with (d/(name+".csv")).open(newline="") as f:
            return list(csv.DictReader(f))
    raw=read("evidence")
    require(Counter((r["case"],tuple(r[k] for k in ("kind","mount","capture","coordinate","value"))) for r in raw)
            == Counter((k,v) for k,(rows,_) in SPECS.items() for v in rows),"witness ledger")
    samples=read("results")
    require(len(samples)==12 and {r["case"] for r in samples}==set(SPECS),"cases")
    for r in samples:
        require(r["effects"]=="0","action boundary")
        require(tuple(r[k] for k in ("status","image_offset","witness_count"))==SPECS[r["case"]][1],"triad result")
    for name,expected in (("datum",0),("off-axis",4),("edge",1)):
        root=ET.parse(d/(name+".svg")).getroot()
        paths={el.get("id"):el.get("d") for el in root if el.tag.endswith("}path")}
        base=paths["datum"].split()[0]
        moved=paths["observed"].split()[0]
        require(base=="M60" and int(moved[1:])-int(base[1:])==expected*5,"image geometry")
    return len(raw)
if __name__=="__main__":
    print("Verified BF031: 12 cases,", check(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("demo")),
          "synthetic witnesses and three SVGs.")
