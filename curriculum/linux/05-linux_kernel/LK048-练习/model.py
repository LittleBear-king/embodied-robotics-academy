"""Paper redo journal: dictionaries only, no filesystem recovery is attempted."""
import hashlib
import json
from pathlib import Path

def digest(tx, records):
    body=json.dumps([tx, sorted(records)], separators=(",",":"), ensure_ascii=True)
    return hashlib.sha256(body.encode("ascii")).hexdigest()

def recover(tx, expected_keys, home, records, marker):
    if marker is None:
        return {"status":"no_committed_tx","home":dict(home)}
    if marker.get("tx") != tx:
        return {"status":"wrong_commit_identity","home":None}
    final={}
    for rid,key,val in records:
        if rid != tx or key not in expected_keys or key in final or type(val) is not int:
            return {"status":"invalid_body","home":None}
        final[key]=val
    if set(final)!=set(expected_keys):
        return {"status":"incomplete_body","home":None}
    if marker.get("digest") != digest(tx,records):
        return {"status":"digest_mismatch","home":None}
    return {"status":"replayed","home":dict(home,**final)}

class PaperJournal:
    def __init__(self, tx, initial, target):
        if not isinstance(tx,str) or not tx or not initial or set(initial)!=set(target):
            raise ValueError("contract")
        if any(not isinstance(k,str) or not k or type(v) is not int
               for obj in (initial,target) for k,v in obj.items()):
            raise ValueError("value")
        self.tx=tx
        self.initial=dict(initial)
        self.target=dict(target)
        self.home=dict(initial)
        self.journal={}
        self.marker=None

    def stage(self, kind, key=None):
        if kind=="persist_body":
            if key not in self.target or key in self.journal or self.marker is not None:
                raise ValueError("body")
            self.journal[key]=(self.tx,key,self.target[key])
        elif kind=="commit":
            if key is not None or self.marker is not None or set(self.journal)!=set(self.target):
                raise ValueError("commit")
            self.marker={"tx":self.tx,"digest":digest(self.tx,self.journal.values())}
        elif kind=="checkpoint":
            if self.marker is None or key not in self.target:
                raise ValueError("checkpoint")
            self.home[key]=self.target[key]
        else:
            raise ValueError("operation")

    def crash_view(self):
        return recover(self.tx,self.target,self.home,list(self.journal.values()),self.marker)

def report():
    spec=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    got={}
    for name, steps in spec["orders"].items():
        j=PaperJournal(spec["tx"],spec["initial"],spec["target"])
        rows=[{"view":j.crash_view()}]
        for row in steps:
            try:
                j.stage(*row)
                label="accepted"
            except ValueError:
                label="rejected"
            rows.append({"operation":row,"state":label,"view":j.crash_view(),
                         "body":sorted(j.journal),"committed":j.marker is not None,"home":dict(j.home)})
        got[name]=rows

    tx=spec["tx"]
    target=spec["target"]
    body=[(tx,key,value) for key,value in sorted(target.items())]
    marker={"tx":tx,"digest":digest(tx,body)}
    got["mutations"]={
        "missing":recover(tx,target,spec["initial"],body[:-1],marker),
        "duplicate":recover(tx,target,spec["initial"],body+body[:1],marker),
        "wrong_body_identity":recover(tx,target,spec["initial"],[(tx+"X",*body[0][1:]),*body[1:]],marker),
        "wrong_commit_identity":recover(tx,target,spec["initial"],body,dict(marker,tx=tx+"X")),
        "wrong_value":recover(tx,target,spec["initial"],[(*body[0][:2],body[0][2]+1),*body[1:]],marker)
    }
    return got

if __name__ == "__main__":
    print(json.dumps(report(),sort_keys=True,ensure_ascii=False))
