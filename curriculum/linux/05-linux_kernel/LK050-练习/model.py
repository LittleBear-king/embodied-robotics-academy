"""An offline virtual-disk analogy; synthetic addresses are never OS paths."""
import hashlib
import json
from pathlib import Path

BASE={"home.data":10,"home.idx":100}
TARGET={"home.data":11,"home.idx":101}
TX="T7"
KEYS={"home.data","home.idx","journal.data","journal.idx","journal.commit"}

def checksum(data,index):
    return hashlib.sha256(json.dumps([TX,data,index],separators=(",",":")).encode()).hexdigest()

def commit():
    return TX+":"+checksum(TARGET["home.data"],TARGET["home.idx"])

class PaperDisk:
    def __init__(self, base_id):
        self.base_id=base_id
        self.stable={}
        self.pending={}

    def write(self,key,value):
        if key not in KEYS or (key!="journal.commit" and type(value) is not int):
            raise ValueError("cell")
        self.pending[key]=value

    def persist(self, keys):
        if len(set(keys))!=len(keys) or any(k not in self.pending for k in keys):
            raise ValueError("persist receipt")
        for k in keys:
            self.stable[k]=self.pending.pop(k)

    def live(self):
        return {**BASE,**self.stable,**self.pending}

    def cut(self):
        return {"base":self.base_id,"overlay":dict(self.stable)}

def recovery(image, expected_base):
    if image["base"]!=expected_base:
        return {"decision":"wrong_base","home":None}
    settled={**BASE,**image["overlay"]}
    home={k:settled[k] for k in BASE}
    marker=settled.get("journal.commit")
    if marker is None:
        # Finite teaching contract recognizes exactly two consistent pairs.
        if home not in (BASE,TARGET):
            return {"decision":"mixed_home_without_commit","home":None}
        return {"decision":"old" if home==BASE else "checkpoint_new","home":home}
    if not isinstance(marker,str) or not marker.startswith(TX+":"):
        return {"decision":"wrong_commit","home":None}
    d=settled.get("journal.data")
    i=settled.get("journal.idx")
    if type(d) is not int or type(i) is not int:
        return {"decision":"incomplete_body","home":None}
    if marker!=TX+":"+checksum(d,i):
        return {"decision":"bad_digest","home":None}
    replay={"home.data":d,"home.idx":i}
    if replay!=TARGET:
        return {"decision":"unexpected_new_pair","home":None}
    return {"decision":"replay_new","home":replay}

def replay(steps):
    disk=PaperDisk("B7")
    out=[]
    for step in steps:
        op,*args=step
        if op=="write":
            key,value=args
            disk.write(key,commit() if value=="commit_for_T7" else value)
        elif op=="persist":
            disk.persist(args)
        else:
            raise ValueError("operation")
        cut=disk.cut()
        out.append({"op":step,"live":disk.live(),"cut":cut,"recovery":recovery(cut,"B7")})
    return out

def report():
    spec=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    return {k:replay(v) for k,v in spec.items()}

if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,ensure_ascii=False))
