"""J097 synthetic as-of joins; neither field telemetry nor root-cause evidence."""
from pathlib import Path
import json

ROLES=("board","firmware","winding","assembly")


def as_of(snapshots,t):
    if t is None:
        return "time_missing",None
    if type(t) is not int or t<0:
        raise ValueError("bad synthetic event timestamp")
    for row in snapshots:
        if row["from"]<=t<row["until"]:
            link={k:row[k] for k in ROLES}
            status="incomplete_lineage" if any(v is None for v in link.values()) else "paper_lineage_found"
            return status,link
    return "no_applicable_version",None


def verify_rows(rows):
    last=None
    for r in rows:
        if set(r)!={"from","until",*ROLES}:
            raise ValueError("bad genealogy row")
        a,b=r["from"],r["until"]
        if type(a) is not int or type(b) is not int or not 0<=a<b or (last is not None and a<last):
            raise ValueError("invalid or overlapping version window")
        for k in ROLES:
            if r[k] is not None and (not isinstance(r[k],str) or not r[k]):
                raise ValueError("malformed paper identity")
        last=b


def trace(d):
    if set(d)!={"scope","versions","events"} or d["scope"]!="synthetic_field_only":
        raise ValueError("paper source only")
    for rows in d["versions"].values():
        verify_rows(rows)
    reports={}
    for e in d["events"]:
        if set(e)!={"id","module","t"} or not e["id"] or e["id"] in reports:
            raise ValueError("bad or duplicate event identity")
        module=e["module"]
        if module not in d["versions"]:
            state,lineage="unknown_module",None
        else:
            state,lineage=as_of(d["versions"][module],e["t"])
        reports[e["id"]]={"state":state,"lineage":lineage}
    return {"evidence":"synthetic_only","events":reports,"real_fault_identified":False,"field_records_written":False}


if __name__=="__main__":
    d=json.loads(Path(__file__).with_name("lineage.json").read_text())
    print(json.dumps(trace(d),sort_keys=True,ensure_ascii=False))
