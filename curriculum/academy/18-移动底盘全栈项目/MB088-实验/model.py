from hashlib import sha256
from pathlib import Path
import json

ROLES=("cfg","cal","model")


def fingerprint(body):
    stable=json.dumps(body,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
    return sha256(stable.encode("ascii")).hexdigest()


def assess(register,request):
    name=request["release"]
    clear=register.get(name)
    if clear is None:
        return "unknown release"
    if request["target"]!=clear["target"]:
        return "target mismatch"
    material=request["materials"]
    if any(k not in material for k in ROLES):
        return "missing role"
    if set(material)!=set(ROLES) or any(material[k]["role"]!=k for k in ROLES):
        return "role mismatch"
    if [material[k]["id"] for k in ROLES]!=clear["ids"]:
        return "tuple mismatch"
    bodies=[material[k]["body"] for k in ROLES]
    if [fingerprint(b) for b in bodies]!=clear["hashes"]:
        return "content mismatch"
    if any(b.get("target")!=clear["target"] or b.get("contract")!=clear["contract"] for b in bodies):
        return "contract mismatch"
    if bodies[2].get("needs")!=clear["ids"][:2]:
        return "dependency mismatch"
    return "qualified"


def history(register,requests,prior):
    output=[]
    for req in requests:
        before=prior
        why=assess(register,req)
        if why=="qualified":
            prior=req["release"]
        output.append(dict(asked=req["release"],before=before,after=prior,reason=why,
                           submitted=why=="qualified"))
    return output


if __name__=="__main__":
    data=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps(history(data["register"],data["requests"],data["prior"]),sort_keys=True))
