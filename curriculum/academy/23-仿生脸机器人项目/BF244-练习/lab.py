from argparse import ArgumentParser
from collections import Counter, deque
from dataclasses import dataclass, replace
from itertools import product
from pathlib import Path
import csv
import sys

DOMAIN=tuple(product(range(-4,5),range(6),range(2)))
ISLAND=(4,5,0)
START=(0,0,0)


def allowed(a):
    x,y,z=a
    return a==ISLAND or (abs(x)+y+z<=5 and (x,y+z)!=(0,2))


def neighbors(a):
    return (tuple(v+(d if i==j else 0) for i,v in enumerate(a))
            for j in range(3) for d in (-1,1))


def reachable():
    static={a for a in DOMAIN if allowed(a)}
    known={START}
    q=deque([START])
    while q:
        for b in neighbors(q.popleft()):
            if b in static and b not in known:
                known.add(b)
                q.append(b)
    return static,known


def observe(a):
    return a[0],a[1]+a[2]


@dataclass(frozen=True)
class Sample:
    key: str
    source: str
    action: tuple
    visible: bool = True
    scope: str = "fixture-v1"


def samples():
    groups=(
        ((0,0,0),10),((1,0,0),5),((-1,0,0),5),((1,2,1),4),
        ((-1,3,0),4),((0,3,0),3),((-4,1,0),1),((4,0,1),1),
        ((0,4,1),1),((2,3,0),3),
    )
    out=[]
    for j,(a,n) in enumerate(groups):
        out.extend(Sample(f"sample-{j}-{k}",f"origin-{j}-{k}",a) for k in range(n))
    out.extend((replace(out[0],key="alias-of-first"),out[0],
                Sample("invisible","independent-invisible",(3,2,0),False),
                Sample("wrong-scope","different-geometry",(0,0,0),scope="another-fixture"),
                Sample("island","unverified-island",ISLAND),
                Sample("forbidden","forbidden-action",(0,2,0))))
    return out


def count(items,static,walk):
    keys,origins=set(),set()
    counts=Counter()
    audit=[]
    for s in items:
        cell=observe(s.action)
        if s.key in keys: status="duplicate-key"
        elif s.source in origins: status="duplicate-origin"
        elif s.scope!="fixture-v1": status="wrong-scope"
        elif s.action not in static: status="not-static"
        elif s.action not in walk: status="not-reachable"
        elif not s.visible: status="missing-observation"
        else:
            status="counted"
            counts[cell]+=1
            origins.add(s.source)
        keys.add(s.key)
        audit.append((s.key,s.source,*s.action,*cell,s.visible,s.scope,status))
    return counts,audit


def map_rows(cells,counts):
    rows=[]
    for y in range(6):
        for x in range(-4,5):
            p=(x,y)
            n=counts[p]
            edge=p in cells and any((x+a,y+b) not in cells and y+b>=0
                                    for a,b in ((1,0),(-1,0),(0,1),(0,-1)))
            tag=("unreachable" if p not in cells else "unsampled" if not n else
                 "rare-edge" if edge and n<=1 else "sampled")
            rows.append((x,y,n,edge,tag))
    return rows


def svg(rows):
    col={"unreachable":"#777","unsampled":"#f6e9cf","rare-edge":"#b04527"}
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="600" height="390" viewBox="0 0 600 390">',
         '<rect width="600" height="390" fill="white"/>',
         '<text x="26" y="23">Visible-space occupancy, not physical measurements</text>']
    for x,y,n,e,t in rows:
        xx,yy=36+(x+4)*54,43+(5-y)*45
        fill=col.get(t,"#548dba" if n<4 else "#2a6698")
        out.append(f'<rect x="{xx}" y="{yy}" width="52" height="43" fill="{fill}" stroke="{("#4d1515" if e else "#fff")}"/>')
        txt="#fff" if t!="unsampled" else "#513815"
        out.append(f'<text x="{xx+26}" y="{yy+27}" text-anchor="middle" fill="{txt}">{n if t!="unreachable" else "x"}</text>')
    for x in range(-4,5):
        out.append(f'<text x="{62+(x+4)*54}" y="330" text-anchor="middle">{x}</text>')
    for y in range(6):
        out.append(f'<text x="16" y="{70+(5-y)*45}">{y}</text>')
    return "\n".join(out+['<text x="35" y="364">Grey: unreachable; tan: no samples; red: rare observed edge; blue: sampled.</text>',
                          "</svg>",""])


def main():
    p=ArgumentParser()
    p.add_argument("--new-dir",type=Path)
    d=p.parse_args().new_dir
    static,walk=reachable()
    cells={observe(a) for a in walk}
    counts,audit=count(samples(),static,walk)
    rows=map_rows(cells,counts)
    rare=[(x,y) for x,y,_,_,t in rows if t=="rare-edge"]
    if static-walk!={ISLAND} or rare!=[(-4,1),(4,1),(0,5)]:
        raise RuntimeError((static-walk,rare))
    totals=(len(static),len(walk),len(cells),len(counts),sum(counts.values()),len(rare))
    header=("static_actions","reachable_actions","reachable_visible_cells","observed_cells","counted_records","rare_edge_cells")
    if d is not None:
        d.mkdir()
        for name,h,items in (
            ("summary.csv",header,[totals]),
            ("density.csv",("x","y","count","edge","state"),rows),
            ("samples.csv",("key","source","a","b","c","x","y","visible","scope","status"),audit),
            ("oracle.csv",("a","b","c","x","y","static","reachable"),
             [(*a,*observe(a),a in static,a in walk) for a in DOMAIN]),
        ):
            with (d/name).open("x",encoding="utf-8",newline="") as f:
                csv.writer(f,lineterminator="\n").writerows([h,*items])
        with (d/"density.svg").open("x",encoding="utf-8") as f:
            f.write(svg(rows))
    csv.writer(sys.stdout,lineterminator="\n").writerows([header,totals])


if __name__=="__main__":
    main()
