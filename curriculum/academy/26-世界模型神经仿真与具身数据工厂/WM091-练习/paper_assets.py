import hashlib
import json
from itertools import product

SCALE = {"mm": 1, "cm": 10}
FIELDS = ("id", "revision", "unit", "span", "origin", "axes", "author", "license", "visual", "blob")

def canonical(d):
    out = {k: d[k] for k in ("id","revision","origin","axes","author","license")}
    out["span_mm"] = d["span"] * SCALE[d["unit"]]
    return json.dumps(out, sort_keys=True, separators=(",", ":"), ensure_ascii=True)

def manifest_equal(a,b):
    return canonical(a) == canonical(b)

def records_equal(a,b):
    if (a["id"],a["revision"]) != (b["id"],b["revision"]):
        return False
    if a["origin"] != b["origin"] or a["axes"] != b["axes"]:
        return False
    xa, xb = a["span"], b["span"]
    widths_equal = (xa == xb if a["unit"] == b["unit"] else
                    xa == 10*xb if a["unit"] == "mm" else 10*xa == xb)
    return widths_equal and a["author"] == b["author"] and a["license"] == b["license"]

def source(text):
    def unique(pairs):
        output = {}
        for k,v in pairs:
            if k in output:
                raise ValueError("duplicate JSON key")
            output[k] = v
        return output
    d = json.loads(text,object_pairs_hook=unique)
    if not isinstance(d,dict) or set(d) != set(FIELDS):
        raise ValueError("field inventory")
    if type(d["span"]) is not int or d["span"] <= 0:
        raise ValueError("span")
    if any(not isinstance(d[k],str) or not d[k].strip() for k in FIELDS if k != "span"):
        raise ValueError("text field")
    if (d["unit"] not in SCALE or d["origin"] not in ("center","corner")
        or d["axes"] not in ("right-up","left-up")):
        raise ValueError("unknown contract")
    return d

def main():
    base = dict(zip(FIELDS,("P","r1","mm",20,"center","right-up","A","class-use","square","paper")))
    fields = [
        ("P","Q"), ("r1","r2"), ("mm","cm"), (2,20),
        ("center","corner"), ("right-up","left-up"), ("A","B"), ("class-use","unknown"),
    ]
    variants = [source(json.dumps(dict(base,**dict(zip(FIELDS[:8],choice)))))
                for choice in product(*fields)]
    for a,b in product(variants,repeat=2):
        if manifest_equal(a,b) != records_equal(a,b):
            raise RuntimeError("comparison disagrees")
    cases = [
        (dict(base,unit="cm",span=2), True), (dict(base,visual="circle"),True),
        (dict(base,blob="other"),True), (dict(base,span=2),False),
        (dict(base,origin="corner"),False), (dict(base,axes="left-up"),False),
        (dict(base,license="unknown"),False), (dict(base,author="B"),False),
        (dict(base,id="Q"),False), (dict(base,revision="r2"),False),
    ]
    for other,wanted in cases:
        if manifest_equal(base,other) != wanted or records_equal(base,other) != wanted:
            raise RuntimeError("named case")
    if hashlib.sha256(base["blob"].encode()).hexdigest() != hashlib.sha256(cases[4][0]["blob"].encode()).hexdigest():
        raise RuntimeError("expected identical bytes, distinct origin")
    for bad in (json.dumps(base)[:-1]+',"id":"Q"}',json.dumps(dict(base,span=True)),json.dumps(dict(base,unit="u"))):
        try:
            source(bad)
        except ValueError:
            continue
        raise RuntimeError("invalid JSON record admitted")
    print(f"pairs={len(variants)**2} named={len(cases)+4} variants={len(variants)}")

if __name__ == "__main__":
    main()
