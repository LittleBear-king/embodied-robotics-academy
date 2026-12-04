"""A clean build of harmless data from a closed synthetic package."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

def sha(data):
    return sha256(data).hexdigest()

KIT={"part":b"ab","preset":b"upper"}
MANIFEST={
    "part":"fb8e20fc2e4c3f248c60c39bd652f3c1347298bb977b8b4d5903b85055620603",
    "preset":"aee610558292023758a4229ddcf75f167c9904313a83cf795232ed7f7e2131c9",
}
GOLD=b"toy:AB\n"

def make(root):
    seen={p.name for p in root.iterdir()}
    if "product" in seen:
        return "DIRTY", None
    if seen!=set(MANIFEST):
        return "INVENTORY", None
    data={name:(root/name).read_bytes() for name in MANIFEST}
    if any(sha(data[name])!=MANIFEST[name] for name in MANIFEST):
        return "INPUT",None
    if data["preset"]!=b"upper":
        raise AssertionError("unexpected preset")
    artifact=root/"product"
    artifact.write_bytes(b"toy:"+data["part"].upper()+b"\n")
    return "BUILT",artifact.read_bytes()

def scenario(files):
    with TemporaryDirectory(prefix="df020-") as temp:
        r=Path(temp)
        for name, raw in files.items():
            (r/name).write_bytes(raw)
        result=make(r)
        if result[0] not in ("BUILT","DIRTY") and (r/"product").exists():
            raise AssertionError("failed input produced new product")
        return result

def check(a,b):
    if a!=b:
        raise AssertionError((a,b))
cases=(
    (KIT,("BUILT",GOLD)),
    (dict(reversed(list(KIT.items()))),("BUILT",GOLD)),
    ({"part":b"ab"},("INVENTORY",None)),
    ({**KIT,"part":b"Ab"},("INPUT",None)),
    ({**KIT,"preset":b"lower"},("INPUT",None)),
    ({**KIT,"extra":b"x"},("INVENTORY",None)),
    ({**KIT,"product":GOLD},("DIRTY",None)),
)
for i,(files, expected) in enumerate(cases,1):
    actual=scenario(files)
    check(actual,expected)
    print(i,actual[0],sha(actual[1]) if actual[1] is not None else "-")
print(f"PASS {len(cases)} independent directory and byte expectations")
