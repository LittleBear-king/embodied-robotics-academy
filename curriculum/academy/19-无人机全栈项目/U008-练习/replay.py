"""Offline synthetic greenhouse interval audit, independent of real clocks."""
import json
CASES=[
 dict(start=0,end=100,seq=0,sim_start=0,sim_end=100,mode="running",samples=1),
 dict(start=100,end=200,seq=1,sim_start=100,sim_end=100,mode="paused",samples=0),
 dict(start=200,end=250,seq=2,sim_start=100,sim_end=150,mode="running",samples=0),
 dict(start=250,end=300,seq=3,sim_start=150,sim_end=150,mode="unknown",samples=0),
 dict(start=300,end=360,seq=4,sim_start=150,sim_end=210,mode="running",samples=1),
]
def audit(rows):
    out=[]
    previous=None
    fields=("start","end","seq","sim_start","sim_end","samples")
    for i,r in enumerate(rows):
        if set(r)!=set(fields)|{"mode"} or any(type(r[k]) is not int or r[k]<0 for k in fields):
            raise ValueError("bad interval fields")
        if r["seq"]!=i or r["end"]<=r["start"] or r["sim_end"]<r["sim_start"]:
            raise ValueError("bad sequence or interval bounds")
        if previous is not None and (r["start"]!=previous["end"] or r["sim_start"]!=previous["sim_end"]):
            raise ValueError("discontinuous ledger")
        dt=r["sim_end"]-r["sim_start"]
        mode=r["mode"]
        if mode=="paused" and dt==0: status="confirmed_pause"
        elif mode=="running" and dt>0: status="progress"
        elif mode=="unknown": status="unknown_mode"
        elif mode in ("running","paused"): status="conflict"
        else: raise ValueError("bad mode")
        out.append(dict(seq=i, receive_ms=r["end"]-r["start"], sim_ms=dt,
                        status=status, samples=r["samples"]))
        previous=r
    return out
if __name__=="__main__": print(json.dumps(audit(CASES),indent=2))
