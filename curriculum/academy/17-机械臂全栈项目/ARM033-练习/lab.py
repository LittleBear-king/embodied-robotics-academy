import argparse
import itertools
import json
from fractions import Fraction as F
from pathlib import Path

V=(4,4,None);A=(3,8,None)


def solve(d,v,a,total,reserve):
    if total<0 or reserve<0:
        return ["INVALID_TIME"]
    budget=total-reserve
    if budget<0:
        return ["RESERVE_EXCEEDS_TOTAL"]
    active=[i for i,x in enumerate(d) if x]
    if not active:
        return ["PAPER_FITS","NO_MOVE",None,None,[],[],"0",str(budget)]
    if any(v[i] is None or a[i] is None for i in active):
        return ["LIMIT_UNKNOWN"]
    if any(v[i]<=0 or a[i]<=0 for i in active):
        return ["INVALID_LIMIT"]
    vv={i:F(v[i],abs(d[i])) for i in active}
    aa={i:F(a[i],abs(d[i])) for i in active}
    cap,acc=min(vv.values()),min(aa.values())
    transit=cap*cap/acc
    if transit>=1:
        shape="TRIANGULAR" if transit>1 else "BOUNDARY"
        time2=4/acc
    else:
        shape="TRAPEZOID"
        time2=(1/cap+cap/acc)**2
    return ["PAPER_FITS" if budget**2>=time2 else "PAPER_SHORT",shape,str(cap),str(acc),
            [i for i,v in vv.items() if v==cap],[i for i,v in aa.items() if v==acc],
            str(time2),str(budget)]


def report():
    return {"cards":{name:solve(d,v,a,F(t),F(r)) for name,d,v,a,t,r in (
           ("trapezoid",(6,-8,0),V,A,5,2),("short_motion",(6,-8,0),V,A,5,F(9,4)),
           ("edge",(3,-4,0),V,A,3,1),("triangle",(1,-2,0),V,A,3,1),
           ("tight_triangle",(1,-2,0),V,A,F(12,5),1),
           ("reserve_over",(6,-8,0),V,A,1,2),("idle_unknown",(0,0,0),V,A,1,1),
           ("moved_unknown",(0,0,1),V,A,4,1),("bad_cap",(1,0,0),(0,4,None),A,4,1),
           ("bad_time",(1,0,0),V,A,1,-1),("speed_tie",(4,-4,0),V,A,4,1),
         )},
         "grid":[[x,y,str(t),str(r),solve((x,y,0),V,A,t,r)]
            for x,y,t,r in itertools.product((0,1,3,6),(-8,-4,-2,0),
                          map(F,("1","2","3","4","5")),map(F,("0","1","2")))],
         "evidence":"SYNTHETIC_ONLY","hardware":"NOT_RUN","path":"AFFINE_PAPER_ONLY",
         "collision":"NOT_CHECKED","dynamics":"NOT_CHECKED"}


def main():
    p=argparse.ArgumentParser();p.add_argument("--new-dir",type=Path,required=True)
    a=p.parse_args()
    r=report()
    a.new_dir.mkdir(exist_ok=False)
    (a.new_dir/"report.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    main()
