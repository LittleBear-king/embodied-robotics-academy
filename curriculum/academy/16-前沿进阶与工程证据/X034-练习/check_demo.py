import json
import sys
from pathlib import Path

raw=list((-4,0,2,3,4,5,6,8,12,None))
known="train-a train-b".split()
truth="-1 -1 -1 -1/2 0 1/2 1 1 1"
expected={
    "reference":("normalize",[-1,1],known,"4","-4 -2 -1 -1/2 0 1/2 1 2 4",truth,{5,6,8,12},"4/9"),
    "wrong_swap":("clip_raw",[-1,1],known,"4","-1 0 1 1 1 1 1 1 1","-5/2 -2 -3/2 -3/2 -3/2 -3/2 -3/2 -3/2 -3/2",set(),"0"),
    "equivalent":("clip_raw",[2,6],known,"4","2 2 2 3 4 5 6 6 6",truth,{5,6,8,12},"4/9"),
    "mixed_fit":("normalize",[-1,1],known+["held-a","held-b"],"7","-11/2 -7/2 -5/2 -2 -3/2 -1 -1/2 1/2 5/2",
                 "-1 -1 -1 -1 -1 -1 -1/2 1/2 1",{8,12},"2/9"),
}
actual=json.loads(Path(sys.argv[1]).read_bytes())
if set(expected)!=set(actual):
    raise SystemExit("scenario identity mismatch")
for key,(first,bounds,ids,mean,intermediate,final,passes,ratio) in expected.items():
    rows=[dict(raw=x,first_value=u,value=v,passed=None if x is None else x in passes)
          for x,u,v in zip(raw,intermediate.split()+[None],final.split()+[None])]
    proof=dict(first=first,limits=bounds,fit_ids=ids,mean=mean,rows=rows,
               observed=9,missing=1,passed=len(passes),rate=ratio)
    if actual[key]!=proof:
        raise SystemExit("independent table mismatch: "+key)
print("four independent paths, nine exact probes and one null each")

