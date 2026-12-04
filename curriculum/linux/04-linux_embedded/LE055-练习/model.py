"""Synthetic SBOM evidence table, not a real scanner or standard exporter."""
import json
from pathlib import Path
FIXTURE=Path(__file__).with_name("cases.json")

def classify(gates):
    return "reject" if False in gates else "unknown" if None in gates else "pass"

def inspect(card):
    b,m=card["baseline"],card["members"]
    identity=lambda row:(row["id"],row["scope"])
    if identity(m)!=identity(b):
        return dict(status="reject",reason="foreign_members")
    expected=set(b["expected"])
    visible=set(m["names"])
    extra=visible-expected
    missing=expected-visible
    membership=False if extra or missing and m["full"] else True if m["full"] else None
    rows={}
    for name,wanted in b["expected"].items():
        observations=[r for r in card["details"] if r["name"]==name]
        fields={}
        for f,tr in wanted.items():
            distinct={r[f] for r in observations if r.get(f) is not None}
            fields[f]=None if not distinct else distinct=={tr}
        if any(identity(r)!=identity(b) for r in observations):
            fields["identity"]=False
        fields["membership"]=True if name in visible else False if m["full"] else None
        rows[name]=dict(status=classify(list(fields.values())),missing=sorted(k for k,v in fields.items() if v is None),
                        conflicts=sorted(k for k,v in fields.items() if v is False))
    overall=[membership]+[{"pass":True,"unknown":None,"reject":False}[r["status"]] for r in rows.values()]
    return dict(status=classify(overall),expected=len(expected),inventory=sorted(visible),rows=rows,
                host="included_conflict" if b["host"] in visible else "out_of_scope" if m["full"] else "unverified",
                legal="not_assessed")

def cases():
    b=json.loads(FIXTURE.read_text())
    m,ds=b["members"],b["details"]
    def edit(**fields):
        return [ds[0],ds[1]|fields]
    return dict(base=b,missing_license=b|{"details":edit(license=None)},
        wrong_license=b|{"details":edit(license="other")},
        old_members=b|{"members":m|{"id":"old"}},old_detail=b|{"details":edit(id="old")},
        partial=b|{"members":m|{"full":False,"names":["diag"]}},
        absent_member=b|{"members":m|{"names":["diag"]}},
        host_found=b|{"members":m|{"full":False,"names":["diag","generator"]}},
        missing_origin=b|{"details":edit(origin=None)},
        conflicting=b|{"details":ds+[ds[1]|{"version":"6"}]})

if __name__=="__main__":
    print(json.dumps({k:inspect(v) for k,v in cases().items()},sort_keys=True))
