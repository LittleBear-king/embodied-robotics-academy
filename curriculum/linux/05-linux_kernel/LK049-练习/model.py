"""Paper routes for ordinary reads. No O_DIRECT, device or cache is used."""
import json
from pathlib import Path

def nat(x):
    return type(x) is int and x>=0

class PaperIO:
    def __init__(self, size, page_width, alignment, misaligned):
        if not (nat(size) and nat(page_width) and page_width and
                misaligned in ("reject","fallback","unknown")):
            raise ValueError("contract")
        if alignment is not None and (len(alignment)!=3 or
                not all(nat(x) for x in alignment) or (any(alignment) and not all(alignment))):
            raise ValueError("alignment model")
        self.size=size
        self.page_width=page_width
        self.alignment=alignment
        self.misaligned=misaligned
        self.cache=set()

    def read(self, requested, pointer, offset, count, delivered=None):
        if requested not in ("direct","buffered") or not all(nat(v) for v in (pointer,offset,count)):
            raise ValueError("request")
        max_return=max(0,min(self.size-offset,count))
        if delivered is not None and (not nat(delivered) or delivered>max_return):
            raise ValueError("return evidence")
        violations=[]
        if count==0 or (offset>=self.size and requested=="buffered"):
            return {"route":"empty","delivered":0,"violations":[],"hit_bytes":None,"processed_window":None}
        if requested=="buffered":
            route="buffered_intent"
        elif self.alignment is None:
            route="unknown_contract"
        elif not any(self.alignment):
            route="unsupported"
        else:
            violations=[key for key,v,alignment in
                        zip(("memory","offset","length"),(pointer,offset,count),self.alignment)
                        if v%alignment]
            route="direct" if not violations else {"reject":"rejected_alignment",
                  "fallback":"buffered_fallback","unknown":"unknown_alignment_outcome"}[self.misaligned]
        actual=max_return if delivered is None else delivered
        hit_bytes=None
        processed_window=None
        if route in ("buffered_intent","buffered_fallback"):
            end=offset+actual
            pages=range(offset//self.page_width,(end-1)//self.page_width+1) if end>offset else ()
            hit_bytes=0
            for page in pages:
                if page in self.cache:
                    hit_bytes+=min(end,(page+1)*self.page_width)-max(offset,page*self.page_width)
                self.cache.add(page)
            if actual:
                processed_window=[offset,end]
        elif route=="direct":
            if actual:
                processed_window=[offset,offset+actual]
        else:
            # No accepted observation for an unsupported, rejected or unknown scenario.
            if delivered is not None:
                raise ValueError("route has no return evidence")
            actual=None
        return {"route":route,"delivered":actual,"violations":violations,"hit_bytes":hit_bytes,
                "processed_window":processed_window}

def report():
    spec=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    out={}
    for key,c in spec.items():
        x=PaperIO(*c["contract"])
        out[key]={"rows":[x.read(*r) for r in c["reads"]],"cache":sorted(x.cache)}
    return out

if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,ensure_ascii=False))
