import json
from pathlib import Path
import sys

references="30 15 -15/2".split()

def record(d,after,residual,decisions,mean,maximum,band):
    rows={}
    for key,u,v,e,p in zip("QMF",references,after,residual,decisions):
        rows[key]=dict(reference=None if p is None else u,perturbed=v,residual=e,passed=p,
                       status="outside_domain" if p is None else "observed")
    return dict(delta=d,rows=rows,passed=sum(x is True for x in decisions),
                known=sum(x is not None for x in decisions),mean_abs=mean,
                max_abs=maximum,planned_pass_band=band.split())

want={
  "0":record("0","30 15 -15/2".split(),"0 0 0".split(),[True]*3,"0","0","1 1"),
  "1/20":record("1/20","63/2 63/4 -57/8".split(),"3/2 3/4 3/8".split(),[True]*3,"7/8","3/2","1 1"),
  "1/10":record("1/10","33 33/2 -27/4".split(),"3 3/2 3/4".split(),
                [False,True,True],"7/4","3","2/3 2/3"),
  "1/5":record("1/5","36 18 -6".split(),"6 3 3/2".split(),[False,False,True],"7/2","6","1/3 1/3"),
  "-1/10":record("-1/10","27 27/2 -33/4".split(),"-3 -3/2 -3/4".split(),
                 [False,True,True],"7/4","3","2/3 2/3"),
  "outside":record("1/10",[None,"33/2","-27/4"],[None,"3/2","3/4"],
                   [None,True,True],"9/8","3/2","2/3 1"),
}
if json.loads(Path(sys.argv[1]).read_bytes()) != want:
    raise SystemExit("independent rational pinhole evidence mismatch")
print("six paper dossiers and exact depths, thresholds, signed errors and missing domain verified")
