"""Paper registry and mount lifecycle, never a real kernel operation."""
import json
from pathlib import Path

def label(x):
    return isinstance(x,str) and bool(x.strip())

class PaperMount:
    def __init__(self):
        self.types={}
        self.contexts={}
        self.mounts={}
        self.namespaces={"N0","N1"}
        self.next_type=1
        self.next_volume=1

    def state(self):
        return {"types":dict(self.types),"contexts":{k:dict(v) for k,v in self.contexts.items()},
                "mounts":sorted([ns,slot,*pair] for (ns,slot),pair in self.mounts.items()),
                "next_type":self.next_type,"next_volume":self.next_volume}

    def step(self, action, *a):
        if action=="register":
            name,=a
            if not label(name) or name in self.types:
                raise ValueError("type name")
            self.types[name]=self.next_type
            self.next_type+=1
            return self.types[name]
        if action=="unregister":
            name,=a
            if name not in self.types:
                raise ValueError("missing type")
            generation=self.types[name]
            if (any(c["type"]==generation for c in self.contexts.values())
                    or any(t==generation for t,v in self.mounts.values())):
                raise ValueError("synthetic live holder")
            del self.types[name]
            return None
        if action=="begin":
            cid,name=a
            if not label(cid) or cid in self.contexts or name not in self.types:
                raise ValueError("begin")
            self.contexts[cid]={"type":self.types[name],"stage":"new","volume":None}
            return None
        if action=="detach":
            ns,slot=a
            if (ns,slot) not in self.mounts:
                raise ValueError("missing view")
            return self.mounts.pop((ns,slot))[1]

        if action not in ("set_mode","prepare","attach","drop"):
            raise ValueError("operation")
        cid,*rest=a
        if cid not in self.contexts:
            raise ValueError("missing context")
        c=self.contexts[cid]
        if action=="set_mode":
            mode,=rest
            if c["stage"]!="new" or mode not in ("ro","rw"):
                raise ValueError("parameter")
            c["stage"]="configured"
            c["mode"]=mode
            return None
        if action=="prepare":
            ok,=rest
            if c["stage"]!="configured" or type(ok) is not bool:
                raise ValueError("prepare")
            if not ok:
                raise ValueError("source rejected")
            c["stage"]="prepared"
            c["volume"]=self.next_volume
            self.next_volume+=1
            return c["volume"]
        if action=="attach":
            ns,slot=rest
            if c["stage"]!="prepared" or ns not in self.namespaces or not label(slot):
                raise ValueError("attach")
            if (ns,slot) in self.mounts:
                raise ValueError("occupied synthetic slot")
            self.mounts[(ns,slot)]=(c["type"],c["volume"])
            del self.contexts[cid]
            return c["volume"]
        if rest:
            raise ValueError("arity")
        del self.contexts[cid]
        return None

def replay(ops):
    m=PaperMount()
    results=[]
    for a in ops:
        try:
            results.append({"ok":m.step(*a)})
        except ValueError as e:
            results.append({"rejected":str(e)})
    return {"returns":results,"state":m.state()}

def report():
    return {k:replay(v) for k,v in json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8")).items()}

if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,ensure_ascii=False))
