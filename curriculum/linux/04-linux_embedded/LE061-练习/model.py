"""Educational evidence cards only; never reads devices or logs."""
import json
from pathlib import Path
FIXTURE=Path(__file__).with_name("cases.json")

def inspect(row):
    out=dict(status="observed",scope=row["plane"],physical_block=None,marked_bad=None,
             ecc=None,durability="not_tested")
    if row["plane"]=="host":
        low,high=row["range"]
        if not 0<=low<high or row.get("page") is not None or row.get("marker") is not None:
            return out|dict(status="reject")
        return out|dict(logical_range=[low,high],result=row["result"])
    if row["plane"]!="raw" or row.get("associated") is False:
        return out|dict(status="reject")
    if row.get("associated") is None or row.get("page") is None:
        return out|dict(status="unknown")
    p=row["page"]
    if type(p) is not int or p<0:
        return out|dict(status="reject")
    block=p//4
    out|=dict(physical_block=block,ecc=row["ecc"])
    marker=row.get("marker")
    if marker is None:
        return out
    if (marker["era"],marker["block"])!=(row["era"],block):
        return out|dict(status="reject")
    return out|dict(marked_bad=marker["marked"])

def possibilities(worlds,observation):
    compatible=[x for x in worlds if x["host"]==observation]
    return dict(block_count=len({x["physical"] for x in compatible}),
                reason_count=len({x["reason"] for x in compatible}))

def report():
    d=json.loads(FIXTURE.read_text())
    p=d["physical"]
    marker=dict(era="r1",block=1,marked=True)
    return dict(logical=inspect(d["logical"]),physical=inspect(p),
        marked=inspect(p|dict(marker=marker)),
        stale=inspect(p|dict(marker=marker|{"era":"old"})),
        unbound=inspect(p|dict(associated=None)),
        invented=inspect(d["logical"]|dict(page=2)),
        identifiability=possibilities(d["worlds"],[2,4,"failed"]))

if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True))
