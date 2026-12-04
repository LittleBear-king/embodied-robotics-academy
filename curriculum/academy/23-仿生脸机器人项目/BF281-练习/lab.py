"""Integer toy tolerance chain; no device, statistics or real dimensions."""
import argparse,csv,itertools
from pathlib import Path
# Joint datum B is shared. Mouth axis M=B+u+v, skin fixing S=B+w.
# Each row is (symbol, nominal, error radius, sensitivity in S-M).
TERMS=(("B",100,10,0),("u",20,3,-1),("v",8,2,-1),("w",38,6,1))
def calc(errors):
    b,u,v,w=[term[1]+e for term,e in zip(TERMS,errors)]
    a=b+u+v
    s=b+w
    return a,s,s-a
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--new-dir",type=Path)
    out=parser.parse_args().new_dir
    group=[]
    for e in itertools.product(*(range(-q[2],q[2]+1) for q in TERMS)):
        a,s,target=calc(e)
        if target!=10-e[1]-e[2]+e[3]: raise RuntimeError(e)
        group.append((*e,a,s,target))
    if (min(r[-1] for r in group),max(r[-1] for r in group))!=(-1,21):
        raise RuntimeError("span")
    cases=(
       ("nominal",(0,0,0,0),10),
       ("high",(0,-3,-2,6),21),
       ("low",(0,3,2,-6),-1),
       ("datum_shift_plus",(10,0,0,0),10),
       ("datum_shift_minus",(-10,0,0,0),10),
       ("opposite_cancels",(0,3,0,3),10),
       ("cross_equal_offset",(0,3,2,5),10),
    )
    witnesses=[]
    for name,e,target in cases:
        a,s,d=calc(e)
        if d!=target: raise RuntimeError(name)
        witnesses.append((name,*e,a,s,d))
    if out:
        out.mkdir()
        for filename,header,rows in (
            ("terms.csv","symbol,nominal,radius,coefficient",TERMS),
            ("grid.csv","err_B,err_u,err_v,err_w,axis,fix,gap",group),
            ("witness.csv","case,err_B,err_u,err_v,err_w,axis,fix,gap",witnesses)):
            with (out/filename).open("x",encoding="utf-8",newline="") as f:
                w=csv.writer(f,lineterminator="\n"); w.writerow(header.split(",")); w.writerows(rows)
    print(f"{len(group)} integer combinations; gap [-1,21]; 7 synthetic witnesses")
if __name__=="__main__": main()
