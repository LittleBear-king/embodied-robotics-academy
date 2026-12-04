"""Make deterministic fingerprints of toy toolchain components; no compiler needed."""
from hashlib import sha256
from pathlib import PurePosixPath
import json
def fingerprint(components):
    required={"compiler","linker","sysroot","startup"}
    if components.keys()!=required: raise ValueError("incomplete toolchain")
    items={}
    for role,(version,files) in components.items():
        seen=set()
        values=[]
        for path,data in files:
            p=PurePosixPath(path)
            if p.is_absolute() or ".." in p.parts or str(p)!=path or path in seen:
                raise ValueError("invalid component key")
            seen.add(path)
            values.append((path,sha256(data).hexdigest()))
        if not values: raise ValueError("empty role")
        items[role]={"version":version,"files":sorted(values)}
    payload=json.dumps(items,sort_keys=True,separators=(",",":")).encode()
    return sha256(payload).hexdigest(),items
if __name__=="__main__":
    base={"compiler":("1",[("bin/cc",b"v1"),("lib/spec",b"default")]),
          "linker":("1",[("bin/ld",b"v1")]),
          "sysroot":("1",[("include/h",b"type")]),
          "startup":("1",[("lib/start",b"init")])}
    baseline,_=fingerprint(base)
    assert fingerprint(dict(reversed(list(base.items()))))[0]==baseline
    assert fingerprint(dict(base,compiler=("1",list(reversed(base["compiler"][1])))))[0]==baseline
    tests=[dict(base,linker=("1",[("bin/ld",b"V1")])),
           dict(base,sysroot=("1",[("include/h",b"TYPE")])),
           dict(base,startup=("1",[("lib/start",b"INIT")])),
           dict(base,linker=("2",base["linker"][1]))]
    for changed in tests:
        key,details=fingerprint(changed)
        assert key!=baseline
        print(key)
    for bad in (dict(base,linker=("1",[])),
                dict(base,linker=("1",[("bin/ld",b"x"),("bin/ld",b"y")])),
                dict(base,linker=("1",[("bin/../ld",b"x")])),
                {k:v for k,v in base.items() if k!="startup"}):
        try: fingerprint(bad)
        except ValueError: pass
        else: raise AssertionError("invalid inventory accepted")
