"""Build tiny invented byte artifacts; no external programs, packages or hardware."""
from hashlib import sha256
import json
def digest(b):
    return sha256(b).hexdigest()
def build(cfg, source):
    if set(cfg)!={"channel","size","endianness"}: raise ValueError("unexpected config key")
    if type(cfg["channel"]) is not int or cfg["channel"] not in range(16):
        raise ValueError("channel not in scope")
    if cfg["size"]!=64 or cfg["endianness"] not in ("little","big"):
        raise ValueError("bad build format")
    return b"DEMO"+bytes((cfg["channel"],))+len(source).to_bytes(2,cfg["endianness"])+bytes.fromhex(digest(source))+bytes(25)
def manifest(cfg,src):
    return {"config":digest(json.dumps(cfg,sort_keys=True,separators=(",",":")).encode()),
            "source":digest(src),"output":digest(build(cfg,src))}
def compare(a,b):
    return {k for k in a if a[k]!=b[k]}
if __name__=="__main__":
    c={"channel":3,"size":64,"endianness":"little"}; src=b"robot demo"; a=manifest(c,src)
    for other, ss, expected in [
       (dict(reversed(list(c.items()))),src,set()),
       (dict(c,channel=4),src,{"config","output"}),
       (dict(c,endianness="big"),src,{"config","output"}),
       (c,b"Robot demo",{"source","output"}),
       (dict(c,endianness="big"),b"",{"source","config","output"})]:
        assert len(build(c,src))==len(build(other,ss))==64
        assert compare(a,manifest(other,ss))==expected
        print(sorted(expected))
    for bad in (dict(c,channel=True),dict(c,x=1),dict(c,size=63)):
        try: build(bad,src)
        except ValueError: pass
        else: raise AssertionError("invalid input admitted")
    assert compare(manifest(c,b""),manifest(dict(c,endianness="big"),b""))=={"config"}
