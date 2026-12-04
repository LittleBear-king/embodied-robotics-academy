"""Fictional global-aperture events; all clock values synthetic."""
import json
CASES=[
 ("A","camera-a",30,34,170),
 ("C","camera-a",60,64,185),
 ("B","camera-a",45,49,185),
 ("D","camera-b",4,8,205),
]
def analyze(rows, offsets=None):
    offsets={} if offsets is None else offsets
    if any(type(k) is not str or type(v) is not int for k,v in offsets.items()): raise ValueError("bad teaching map")
    seen=set(); max_t={}; order=[]; result=[]; prev=None
    for name,epoch,start,end,recv in rows:
        if not name or not epoch or name in seen: raise ValueError("bad identity")
        if any(type(v) is not int or v<0 for v in (start,end,recv)) or end<start or prev is not None and recv<prev:
            raise ValueError("bad clock bounds")
        r={"id":name,"integration_ms":end-start,"receive_gap_ms":None if prev is None else recv-prev,
           "earlier_exposure_start":start<max_t.get(epoch,start),"after_end_delay_ms":None}
        if epoch in offsets:
            d=recv-(end+offsets[epoch])
            if d<0: raise ValueError("map contradicts causal order")
            r["after_end_delay_ms"]=d
        max_t[epoch]=max(start,max_t.get(epoch,start))
        prev=recv; seen.add(name)
        result.append(r)
    return result
if __name__=="__main__":
    print(json.dumps({"unmapped":analyze(CASES),"world_A":analyze(CASES,{"camera-a":100}),
                      "world_B":analyze(CASES,{"camera-a":110})},indent=2))
