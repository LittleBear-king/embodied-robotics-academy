"""Observe, classify and conserve synthetic client requests; no traffic generated."""
from dataclasses import dataclass
from fractions import Fraction as F
from math import ceil
from collections import Counter
import json

@dataclass(frozen=True)
class Observation:
    ticket:str
    client:str        # success / error / abandon / pending
    latency:int       # observed time to client terminal event or last observation
    server:str        # completed / failed / stopped / pending

DATA=[Observation(str(i),"success",40,"completed") for i in range(8)]+[
      Observation("slow-a","abandon",300,"completed"),
      Observation("slow-b","abandon",300,"stopped"),
      Observation("error","error",100,"failed"), Observation("open","pending",80,"pending")]

def report(rows, filtered=False):
    if len({r.ticket for r in rows})!=len(rows): raise ValueError("duplicate ticket")
    if any(r.client not in {"success","error","abandon","pending"} or r.latency<0 for r in rows):
        raise ValueError("invalid observation")
    kept=[r for r in rows if not filtered or r.client!="abandon"]
    c=Counter(r.client for r in kept)
    settled=len(kept)-c["pending"]
    times=sorted(r.latency for r in kept if r.client=="success")
    ratio=lambda n,d:str(F(n,d)) if d else None
    return dict(original=len(rows),counted=len(kept),excluded=len(rows)-len(kept),
        counts={k:c[k] for k in ("success","error","abandon","pending")},
        observed_success_over_offered=ratio(c["success"],len(kept)),
        success_over_settled=ratio(c["success"],settled),
        possible_final_success=[ratio(c["success"],len(kept)),ratio(c["success"]+c["pending"],len(kept))],
        successful_latency_p90=times[ceil(F(9,10)*len(times))-1] if times else None,
        server_completed_for_abandoned=sum(r.client=="abandon" and r.server=="completed" for r in kept))
if __name__=="__main__":
    print(json.dumps({"honest":report(DATA),"deleted_slow":report(DATA,True)},indent=2))
