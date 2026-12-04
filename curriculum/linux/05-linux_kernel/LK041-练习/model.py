"""Paper descriptor tables. No actual open, read, fork, or unlink on scenarios."""
import json
from pathlib import Path

def nat(x):
    return type(x) is int and x >= 0

def name(x):
    return isinstance(x,str) and bool(x.strip())

class PaperVFS:
    def __init__(self):
        self.paths={}
        self.data={}
        self.descriptions={}
        self.tables={"P":{}}
        self.next_object=1
        self.next_desc=1

    def _new_slot(self, tab, d):
        fd=0
        while fd in tab:
            fd+=1
        tab[fd]=d
        return fd

    def _collect(self):
        live_desc={d for tb in self.tables.values() for d in tb.values()}
        self.descriptions={d:v for d,v in self.descriptions.items() if d in live_desc}
        live_objects=set(self.paths.values()) | {v[0] for v in self.descriptions.values()}
        self.data={i:v for i,v in self.data.items() if i in live_objects}

    def step(self, op, *args):
        if op=="publish":
            key,text=args
            if not name(key) or not isinstance(text,str) or not text.isascii() or key in self.paths:
                raise ValueError("publish")
            i=self.next_object
            self.next_object+=1
            self.paths[key]=i
            self.data[i]=text
            return i
        if op=="unlink":
            key,=args
            if not name(key) or key not in self.paths:
                raise ValueError("path")
            del self.paths[key]
            self._collect()
            return None
        if op=="fork":
            parent,child=args
            if not name(parent) or parent not in self.tables or not name(child) or child in self.tables:
                raise ValueError("fork")
            self.tables[child]=dict(self.tables[parent])
            return None

        if op not in ("open","dup","close","seek","read","pread"):
            raise ValueError("operation")
        worker,*tail=args
        if not name(worker) or worker not in self.tables:
            raise ValueError("task")
        tb=self.tables[worker]
        if op=="open":
            key,=tail
            if not name(key) or key not in self.paths:
                raise ValueError("path")
            d=self.next_desc
            self.next_desc+=1
            self.descriptions[d]=(self.paths[key],0)
            return self._new_slot(tb,d)

        fd,*params=tail
        if not nat(fd) or fd not in tb:
            raise ValueError("descriptor")
        d=tb[fd]
        oid,at=self.descriptions[d]
        if op in ("dup","close") and params:
            raise ValueError("arity")
        if op=="dup":
            return self._new_slot(tb,d)
        if op=="close":
            del tb[fd]
            self._collect()
            return None
        if op=="seek":
            pos,=params
            if not nat(pos):
                raise ValueError("position")
            self.descriptions[d]=(oid,pos)
            return pos
        if op=="pread":
            pos,quantity=params
        else:
            quantity,=params
            pos=at
        if not nat(quantity) or not nat(pos):
            raise ValueError("range")
        out=self.data[oid][pos:pos+quantity]
        if op=="read":
            self.descriptions[d]=(oid,at+len(out))
        return out

    def snapshot(self):
        return {"paths":dict(self.paths),"objects":dict(self.data),
                "open_descriptions":dict(self.descriptions),
                "tables":{k:dict(v) for k,v in self.tables.items()}}

def report():
    cases=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    result={}
    for title, ops in cases.items():
        m=PaperVFS()
        result[title]={"returns":[m.step(*op) for op in ops],"final":m.snapshot()}
    return result

if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,ensure_ascii=False))
