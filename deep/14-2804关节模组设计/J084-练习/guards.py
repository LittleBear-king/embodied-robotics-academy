"""J084 offline protection evidence replay, not stall generation or device control."""
from pathlib import Path
import json
import math

FRESH_MS=20
DWELL_MS=30
MAX_GAP_MS=10


def replay(frames):
    alarm=None
    held_since=None
    previous=None
    log=[]
    for row in frames:
        if set(row)!={"t_ms","age_ms","request","velocity","effort","stop_ack"}:
            raise ValueError("invalid paper frame shape")
        t,age,q,v,e=(row[k] for k in ("t_ms","age_ms","request","velocity","effort"))
        ack=row["stop_ack"]
        if type(ack) is not bool or any(type(x) not in (int,float) or not math.isfinite(x) for x in (t,age,q,v,e)):
            raise ValueError("nonfinite signal or bad paper type")
        if t<0 or (previous is not None and t<=previous):
            raise ValueError("timestamps must increase")
        if alarm is None:
            if not 0<=age<=FRESH_MS or (previous is not None and t-previous>MAX_GAP_MS):
                alarm="invalid_observations"
            else:
                candidate=(abs(q)>=.5 and abs(v)<=.02 and abs(e)>=.4)
                if not candidate:
                    held_since=None
                elif held_since is None:
                    held_since=t
                elif t-held_since>=DWELL_MS:
                    alarm="paper_suspected_stall_pattern"
        previous=t
        log.append({"t_ms":t,"request_for_review":alarm,"recorded_ack":ack})
    return {"first_reason":alarm,"samples":log,"physical_stall_proved":False,
            "physical_shutdown_proved":False,"continuous_rating_from_this":False}


if __name__=="__main__":
    data=json.loads(Path(__file__).with_name("records.json").read_text(encoding="utf-8"))
    for name, frames in data.items():
        print(name,json.dumps(replay(frames),ensure_ascii=False,sort_keys=True))
