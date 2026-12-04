from argparse import ArgumentParser
from pathlib import Path
import csv
import json
import sys

SIZE=29
START=(14,14)
OFFSETS=tuple((x,y) for y in (-1,0,1) for x in (-1,0,1))
WEAK=(0,0,0,0,2,0,0,0,0)
MARK=(35,4,0,8,48,17,0,10,25)
CASES=(
    ("clear",(3,1),True,100,None,None),
    ("weak-decoy",(-4,2),True,100,(5,-3),"weak"),
    ("occluded",(2,-4),False,100,None,None),
    ("occluded-decoy",(-3,4),False,100,(-6,-5),"weak"),
    ("duplicate",(2,0),True,100,(-4,2),"same"),
    ("lit",(4,-2),True,104,None,None),
    ("outside",(10,0),True,100,None,None),
    ("clear-reverse",(-2,-3),True,100,None,None),
)


def canvas(level):
    return [[level]*SIZE for _ in range(SIZE)]


def stamp(img,xy,pattern):
    x,y=xy
    for (dx,dy),v in zip(OFFSETS,pattern):
        img[y+dy][x+dx]+=v


def patch(img,x,y):
    return tuple(img[y+dy][x+dx] for dx,dy in OFFSETS)


def build(mode,case):
    name,(dx,dy),visible,level,decoy,kind=case
    initial,current=canvas(100),canvas(level)
    # In the marked condition the visible ink layer is generated independently.
    pattern=WEAK if mode=="plain" else tuple(x+y for x,y in zip(WEAK,MARK))
    stamp(initial,START,pattern)
    truth=(START[0]+dx,START[1]+dy)
    if visible:
        stamp(current,truth,pattern)
    if decoy is not None:
        d=(START[0]+decoy[0],START[1]+decoy[1])
        stamp(current,d,WEAK if kind=="weak" else pattern)
    return initial,current,truth,visible


def track(first,second):
    template=patch(first,*START)
    candidates=[]
    for y in range(START[1]-7,START[1]+8):
        for x in range(START[0]-7,START[0]+8):
            score=sum((a-b)**2 for a,b in zip(template,patch(second,x,y)))
            candidates.append((score,x,y))
    candidates.sort()
    best,x,y=candidates[0]
    margin=candidates[1][0]-best
    return ((x,y) if best<=150 and margin>=2 else None),best,margin


def outcome(est,truth,visible):
    if est is None:
        return "abstain-visible" if visible else "abstain-occluded"
    return "correct" if visible and est==truth else "wrong-visible" if visible else "false-occluded"


def montage(images):
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="850" height="440" viewBox="0 0 850 440">',
         '<rect width="850" height="440" fill="white"/>']
    chosen=("clear","weak-decoy","occluded-decoy","duplicate")
    for j,c in enumerate(chosen):
        x=25+210*j
        out.append(f'<text x="{x}" y="25">{c}</text>')
        for i,m in enumerate(("plain","marked")):
            y=58+190*i
            for k,img in enumerate(images[m,c]):
                xx=x+88*k
                for py,row in enumerate(img):
                    for px,value in enumerate(row):
                        if value!=row[0] or px==0 and py==0:
                            if px==0 and py==0:
                                out.append(f'<rect x="{xx}" y="{y}" width="87" height="87" fill="rgb({value},{value},{value})"/>')
                            else:
                                out.append(f'<rect x="{xx+3*px}" y="{y+3*py}" width="3" height="3" fill="rgb({value},{value},{value})"/>')
            out.append(f'<text x="{x}" y="{y+105}" font-size="12">{m}: source / target</text>')
    return "\n".join(out+['<text x="25" y="421">Exact toy image pixels at common scale (3x); no real footage.</text>',
                           "</svg>",""])


def main():
    p=ArgumentParser()
    p.add_argument("--new-dir",type=Path)
    d=p.parse_args().new_dir
    images,rows,summary={},[],[]
    for mode in ("plain","marked"):
        counts={}
        for item in CASES:
            name=item[0]
            before,after,truth,visible=build(mode,item)
            images[mode,name]=before,after
            selected,score,margin=track(before,after)
            state=outcome(selected,truth,visible)
            counts[state]=counts.get(state,0)+1
            rows.append((mode,name,*truth,visible,*(selected or ("unknown","unknown")),score,margin,state))
        correct=counts.get("correct",0)
        wrong=counts.get("wrong-visible",0)+counts.get("false-occluded",0)
        published=correct+wrong
        total=len(CASES)
        visible=sum(c[2] for c in CASES)
        summary.append((mode,total,visible,published,correct,wrong,
                        counts.get("abstain-visible",0),counts.get("abstain-occluded",0),
                        f"{wrong}/{published}",f"{wrong}/{total}",f"{published}/{total}"))
    if [r[1:8] for r in summary]!=[(8,6,3,2,1,4,1),(8,6,4,4,0,2,2)]:
        raise RuntimeError(summary)
    by={(r[0],r[1]):r[-1] for r in rows}
    for mode in ("plain","marked"):
        if by[mode,"duplicate"]!="abstain-visible":
            raise RuntimeError("duplicate landed on one arbitrarily")
    if by["plain","occluded-decoy"]!="false-occluded":
        raise RuntimeError("false-mark witness unavailable")
    header=("group","total","visible","published","correct","wrong","abstain_visible",
            "abstain_occluded","wrong_per_published","wrong_per_attempt","publish_rate")
    if d is not None:
        d.mkdir()
        for name,h,data in (
            ("summary.csv",header,summary),
            ("trials.csv",("group","scenario","truth_x","truth_y","visible","chosen_x",
                           "chosen_y","best_ssd","runner_up_margin","outcome"),rows),
        ):
            with (d/name).open("x",encoding="utf-8",newline="") as f:
                csv.writer(f,lineterminator="\n").writerows([h,*data])
        with (d/"pixels.json").open("x",encoding="ascii") as f:
            json.dump({f"{mode}/{case}": frames for (mode,case),frames in images.items()},
                      f,sort_keys=True,separators=(",",":"))
            f.write("\n")
        with (d/"comparison.svg").open("x",encoding="utf-8") as f:
            f.write(montage(images))
    csv.writer(sys.stdout,lineterminator="\n").writerows([header,*summary])


if __name__=="__main__":
    main()
