"""Compare harmless educational data records from two isolated temporary directories."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

def need(condition, detail):
    if not condition:
        raise AssertionError(detail)

def digest(blob):
    return sha256(blob).hexdigest()

def build(root, payload, label, target, include_location=False):
    source=root/"input"
    source.write_bytes(payload)
    output=root/"artifact"
    data=source.read_bytes()
    meta=label if not include_location else label+b"@"+target
    output.write_bytes(len(meta).to_bytes(1,"big")+meta+data)
    return (digest(data),digest(label),output.read_bytes())

gold=b"\x03labCAT"
with TemporaryDirectory(prefix="df016-left-") as a, TemporaryDirectory(prefix="df016-right-") as b:
    left=build(Path(a),b"CAT",b"lab",b"left")
    right=build(Path(b),b"CAT",b"lab",b"right")
    need(left==right and left[2]==gold,(left,right))
    print("baseline",digest(left[2]))
    print("equal",left[2]==right[2])
    changed=build(Path(b),b"BAT",b"lab",b"right")
    need(left[0]!=changed[0] and left[1]==changed[1] and changed[2]==b"\x03labBAT",changed)
    print("source-drift",digest(changed[2]))
    leaked=build(Path(a),b"CAT",b"lab",b"left",True)
    changed=build(Path(b),b"CAT",b"lab",b"right",True)
    need(leaked[:2]==changed[:2]==left[:2] and leaked[2]==b"\x08lab@leftCAT"
         and changed[2]==b"\x09lab@rightCAT" and leaked[2]!=changed[2],changed)
    print("hidden-input",digest(changed[2]))
    changed=build(Path(b),b"CAT",b"tag",b"right")
    need(left[0]==changed[0] and left[1]!=changed[1] and changed[2]==b"\x03tagCAT",changed)
    print("recipe-input",digest(changed[2]))
print("PASS 4 independent byte and provenance expectations")
