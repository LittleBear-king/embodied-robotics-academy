from argparse import ArgumentParser
from fractions import Fraction as F
from pathlib import Path
import csv
import sys

A, B = (F(3), F(1)), (F(1), F(3))
Q = F(1,4)
NOISE = F(1,8)
TIMES = (0,20,40,60,80)
CASES = {
    "primary": ((0,0),(1,1),(2,F(31,16)),(3,F(49,16)),(4,4)),
    "repeat": ((0,0),(1,1),(2,F(31,16)),(3,F(49,16)),(4,4)),
    "weak": ((0,0),(1,F(15,16)),(2,2),(3,F(49,16)),(4,4)),
    "second": ((0,0),(1,1),(2,0),(3,-1),(4,0)),
}
WORLD_NOISE = (F(0),F(1,8),F(-1,8),F(1,16),F(0))


def dot(p, row):
    return p[0]*row[0]+p[1]*row[1]


def quantize(v, q):
    return ((v/q+F(1,2))//1)*q


def assess(name, rows, noise, quantum, mask):
    if len(rows)!=len(TIMES) or len(mask)!=len(TIMES) or not any(mask):
        return ("unknown",None,None,None), []
    E=noise+quantum/2
    observed=[abs(dot(A,r)-dot(B,r)) for r,m in zip(rows,mask) if m]
    gap=max(observed)
    pair=max((abs(u*z-v*w) for i,(u,v) in enumerate(rows) if mask[i]
              for j,(w,z) in enumerate(rows) if mask[j]),default=0)
    data=[]
    for t,r,m,e in zip(TIMES,rows,mask,WORLD_NOISE):
        a,b=dot(A,r),dot(B,r)
        ya=quantize(a+e,quantum) if m and abs(e)<=noise else None
        data.append((name,t,*r,m,a,b,ya,abs(a-b) if m else None))
    return ("separated" if gap>2*E else "not-guaranteed",gap,gap-2*E,pair),data


def main():
    p=ArgumentParser()
    p.add_argument("--new-dir",type=Path)
    out=p.parse_args().new_dir
    yes=(True,)*5
    no=(False,)*5
    spec=[(k,v,NOISE,Q,yes) for k,v in CASES.items()]+[
        ("second-noisy",CASES["second"],F(5),Q,yes),
        ("second-coarse-readout",CASES["second"],NOISE,F(20),yes),
        ("second-masked",CASES["second"],NOISE,Q,(True,True,False,False,False)),
        ("all-missing",CASES["second"],NOISE,Q,no),
        ("on-envelope",((0,0),(1,F(3,4)),(2,2),(3,3),(4,4)),NOISE,Q,yes),
    ]
    expected={
        "primary":("not-guaranteed",F(1,8),F(-3,8)),
        "repeat":("not-guaranteed",F(1,8),F(-3,8)),
        "weak":("not-guaranteed",F(1,8),F(-3,8)),
        "second":("separated",F(8),F(15,2)),
        "second-noisy":("not-guaranteed",F(8),F(-9,4)),
        "second-coarse-readout":("not-guaranteed",F(8),F(-49,4)),
        "second-masked":("not-guaranteed",F(0),F(-1,2)),
        "all-missing":("unknown",None,None),
        "on-envelope":("not-guaranteed",F(1,2),F(0)),
    }
    results, records=[],[]
    for name,rows,n,q,mask in spec:
        result,data=assess(name,rows,n,q,mask)
        if result[:3]!=expected[name]:
            raise RuntimeError((name,result))
        results.append((name,n,q,2*n+q,*result))
        records+=data
    # A and B give the same recorded bins with separate admissible noise realizations.
    for row in CASES["primary"]:
        a,b=dot(A,row),dot(B,row)
        midpoint=(a+b)/2
        if max(abs(a-midpoint),abs(b-midpoint))>NOISE:
            raise RuntimeError("missing explicit ambiguity witness")
        if quantize(a+(midpoint-a),Q)!=quantize(b+(midpoint-b),Q):
            raise RuntimeError("witness did not yield identical bins")
    for row in records:
        name,t,u,v,visible,a,b,read,gap=row
        if name=="second" and visible and abs(read-b)<=NOISE+Q/2 and gap>2*NOISE+Q:
            raise RuntimeError("candidate B escaped exclusion")
    head=("case","noise_bound","quantum","combined_width","status",
          "max_observed_gap","separation_margin","max_row_determinant")
    encode=lambda row: tuple("unknown" if x is None else x for x in row)
    results=[encode(x) for x in results]
    if out is not None:
        out.mkdir()
        for name,header,data in (
            ("summary.csv",head,results),
            ("traces.csv",("case","time_ms","u","v","visible",
                           "ideal_A","ideal_B","recorded_A","ideal_gap"),[encode(x) for x in records]),
        ):
            with (out/name).open("x",encoding="utf-8",newline="") as f:
                csv.writer(f,lineterminator="\n").writerows([header,*data])
    csv.writer(sys.stdout,lineterminator="\n").writerows([head,*results])


if __name__=="__main__":
    main()
