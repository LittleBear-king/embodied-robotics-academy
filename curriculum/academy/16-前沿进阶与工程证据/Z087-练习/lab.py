import json
import sys
from collections import Counter
from fractions import Fraction as Q
from itertools import product
from pathlib import Path

def release(raw, flag, offset_ok, model_ok, offset, ratio, center):
    if flag != "fresh":
        return "not_fresh", None, None
    if not offset_ok:
        return "no_offset", None, None
    loaded = raw-offset
    if not model_ok:
        return "no_model", str(loaded), None
    free = loaded+ratio*(loaded-center)
    return "recover", str(loaded), str(free)

def report():
    rows=[]
    for f,k,h,s,b,flag,ob,mb in product((0,6),(1,2),(0,1,2),(0,3),(0,1),
            ("fresh","missing","stale"),(False,True),(False,True)):
        free = Q(f,k)
        loaded = Q(f+h*s,k+h)
        raw = {"fresh":loaded+b,"missing":None,"stale":Q(3)}[flag]
        tag,loaded_est,free_est=release(raw,flag,ob,mb,b,Q(h,k),s)
        rows.append([f,k,h,s,b,flag,ob,mb,str(free),str(loaded),
                     None if raw is None else str(raw),tag,loaded_est,free_est])
    f,k,h,s=6,2,1,0
    xa=Q(f+h*s,k+h)
    anchors=dict(cancel=[str(Q(f,k)),str(xa),str(xa+1)],
                 frequency2=[k,k+h],
                 interval=[str(xa+r*xa) for r in [Q(0),Q(1,2)]],
                 equivalent_load=[[str(Q(F,1+2)),str(Q(F,2+1))] for F in [0,3,6]],
                 free_at_6=[str(Q(6,1)),str(Q(6,2))])
    return dict(version="Z087.paper.1",rows=rows,anchors=anchors,
                counts=dict(Counter(row[11] for row in rows)))

def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: lab.py NEW_DIRECTORY")
    dest=Path(sys.argv[1])
    dest.mkdir()
    (dest/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",
                                    encoding="utf-8")

if __name__=="__main__":
    main()
