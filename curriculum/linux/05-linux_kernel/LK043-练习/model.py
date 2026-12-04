"""Associations, entity metadata, and cache observations in fixed dictionaries."""
import json
from pathlib import Path

class PaperNames:
    def __init__(self):
        self.names = {"A":{}, "B":{}}
        self.epoch = {"A":0, "B":0}
        self.cache = {}
        self.meta = {}
        self.next_id = 1

    def _key(self, directory, basename):
        if directory not in self.names or not isinstance(basename,str) or not basename or "/" in basename:
            raise ValueError("key")
        return directory,basename

    def _publish(self, key, oid):
        d,b=key
        if b in self.names[d]:
            raise ValueError("occupied")
        self.names[d][b]=oid
        self.epoch[d]+=1

    def step(self, action, *args):
        if action=="create":
            d,b,tag=args
            key=self._key(d,b)
            if not isinstance(tag,str):
                raise ValueError("tag")
            oid=self.next_id
            self._publish(key,oid)
            self.next_id+=1
            self.meta[oid]=tag
            return oid
        if action=="link":
            oldd,oldb,newd,newb=args
            self._key(oldd,oldb)
            new=self._key(newd,newb)
            oid=self.names[oldd].get(oldb)
            if oid is None:
                raise ValueError("absent source")
            self._publish(new,oid)
            return oid
        if action in ("unlink","lookup","cache","evict","tag"):
            d,b,*rest=args
            key=self._key(d,b)
            if action=="tag":
                tag,=rest
                oid=self.names[d].get(b)
                if oid is None or not isinstance(tag,str):
                    raise ValueError("tag")
                self.meta[oid]=tag
                return oid
            if rest:
                raise ValueError("arity")
            if action=="unlink":
                if b not in self.names[d]:
                    raise ValueError("absent name")
                del self.names[d][b]
                self.epoch[d]+=1
                live={oid for names in self.names.values() for oid in names.values()}
                self.meta={oid:v for oid,v in self.meta.items() if oid in live}
                return None
            if action=="evict":
                self.cache.pop(key,None)
                return None
            old=self.cache.get(key)
            if action=="cache":
                return {"state":"unknown","reason":"cold" if old is None else "stale"} if (
                    old is None or old[0]!=self.epoch[d]) else {
                    "state":"positive" if old[1] is not None else "negative","entity":old[1]}
            route="cold" if old is None else "hit" if old[0]==self.epoch[d] else "revalidate"
            oid=old[1] if route=="hit" else self.names[d].get(b)
            self.cache[key]=(self.epoch[d],oid)
            return {"source":route,"state":"positive" if oid is not None else "negative",
                    "entity":oid,"tag":self.meta[oid] if oid is not None else None}
        raise ValueError("operation")

    def snapshot(self):
        return { "names":{d:dict(v) for d,v in self.names.items()}, "epoch":dict(self.epoch),
                 "entities":dict(self.meta),
                 "links":{oid:sum(oid == v for d in self.names.values() for v in d.values())
                          for oid in self.meta}}

def report():
    cases=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    result={}
    for title, actions in cases.items():
        x=PaperNames()
        result[title]={"returns":[x.step(*a) for a in actions],"final":x.snapshot()}
    return result

if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,ensure_ascii=False))
