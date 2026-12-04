"""Fictional eight-pixel chart. No external images or GUI."""
import json
from pathlib import Path
P=Path(__file__).resolve().parent
def load():
    d=json.loads((P/"fixture.json").read_text(encoding="utf-8"))
    return d["width"],d["height"],tuple(tuple(tuple(q) for q in row) for row in d["rgb_rows"])
def transform(rows, swap=False, mirror=False):
    return tuple(tuple(q[::-1] if swap else q for q in (reversed(row) if mirror else row)) for row in rows)
def diagnose(flat,w,h,chart):
    if len(chart)!=h or any(len(row)!=w for row in chart) or len(flat)!=w*h*3:
        raise ValueError("invalid shape")
    if any(type(x) is not int or not 0<=x<=255 for x in flat):
        raise ValueError("invalid channel values")
    got=tuple(tuple(tuple(flat[(y*w+x)*3:(y*w+x)*3+3]) for x in range(w)) for y in range(h))
    return [{"order":"BGR" if b else "RGB","mirrored":m}
            for b in (False,True) for m in (False,True) if transform(chart,b,m)==got]
def pack(rows): return [v for row in rows for pix in row for v in pix]
def main():
    w,h,chart=load()
    print(json.dumps({f"{b}/{m}":diagnose(pack(transform(chart,b,m)),w,h,chart)
                     for b in (False,True) for m in (False,True)},indent=2))
if __name__=="__main__":main()
