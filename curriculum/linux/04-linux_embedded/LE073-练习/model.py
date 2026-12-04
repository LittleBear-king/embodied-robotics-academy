import json
from pathlib import Path

KINDS=("queue","runnable","cpu","blocked")
IDENTITY=("request","thread","clock")

def partition(c, rows, meter=None):
    start,end=c["start"],c["end"]
    if type(start) is not int or type(end) is not int or end<=start:
        raise ValueError("window")
    totals=dict.fromkeys(KINDS,0)
    previous=start
    for kind,a,b in sorted(rows,key=lambda x:x[1]):
        if (kind not in KINDS or type(a) is not int or type(b) is not int
            or not start<=a<b<=end or a<previous):
            raise ValueError("interval")
        totals[kind]+=b-a
        previous=b
    wall=end-start
    unknown=wall-sum(totals.values())
    low,high=totals["cpu"],totals["cpu"]+unknown
    remainder=unknown
    status="meter-absent"
    if meter is not None:
        if any(meter[k]!=c[k] for k in IDENTITY+("start","end")):
            status="meter-scope-conflict"
        elif type(meter["cpu"]) is not int or not low<=meter["cpu"]<=high:
            status="meter-total-conflict"
        else:
            status="meter-compatible"
            remainder=unknown-(meter["cpu"]-low)
            low=high=meter["cpu"]
    return dict(totals=totals,wall=wall,unknown=unknown,cpu=[low,high],
                runnable=[totals["runnable"],totals["runnable"]+remainder],
                meter=status)

def fixtures():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    f=fixtures()
    c=f["context"]
    print(json.dumps({k:partition(c,f[k],c|dict(cpu=6)) for k in ("A","B")}
          |{"partial":partition(c,f["A"],c|dict(cpu=7)),
            "conflict":partition(c,f["A"],c|dict(cpu=9))},sort_keys=True))
