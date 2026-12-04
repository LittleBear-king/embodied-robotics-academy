"""Deterministic replay of invented events. No actual timers or sensors."""
from pathlib import Path
import json
HERE=Path(__file__).resolve().parent
def audit(rows):
    out=[]; known={}; last={}; prev=None
    for source,epoch,seq,stamp,recv,val in rows:
        if any(type(s) is not str or not s.strip() for s in (source,epoch)):
            raise ValueError("missing source or epoch")
        if any(type(x) is not int or x<0 for x in (seq,stamp,recv)) or type(val) is not int:
            raise ValueError("bad number")
        if prev is not None and recv<prev: raise ValueError("host order")
        prev=recv
        key=source,epoch,seq
        series=source,epoch
        if key in known:
            if known[key]!=(stamp,val): raise ValueError("contradictory update")
            kind="repeated_latest" if last[series]==key else "repeated_older"
        else:
            kind="first_seen"
            known[key]=(stamp,val)
            if series not in last or seq>last[series][2]:
                last[series]=key
        out.append(dict(key=list(key),host_ms=recv,kind=kind,latest_seq=last[series][2]))
    return dict(published=len(out),unique_updates=len(known),
                repeated=len(out)-len(known),records=out)
def load():return json.loads((HERE/"fixture.json").read_text(encoding="utf-8"))
if __name__=="__main__":print(json.dumps(audit(load()),indent=2))
