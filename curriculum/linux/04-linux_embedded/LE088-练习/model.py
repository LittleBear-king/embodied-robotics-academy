import json
from pathlib import Path

def to_old(current):
    fine=current["fine"]
    if type(current["extension"]) is not bool or (fine is not None and
          (type(fine) is not int or not -12<=fine<=12)):
        raise ValueError("new domain")
    if current["extension"] or (fine is not None and fine % 4):
        return False,None
    return True,None if fine is None else fine//4

def valid_old(r,device):
    if r is None:
        return False
    value=r.get("coarse")
    return (r["device"]==device and r["verified"] is True and type(r["generation"]) is int
            and r["generation"]>=0 and (value is None or type(value) is int and -3<=value<=3)
            and "coarse" in r)

def decide(f,allow_snapshot):
    g=f["current"]["generation"]
    if type(g) is not int or g<0 or type(allow_snapshot) is not bool:
        raise ValueError("contract")
    possible,value=to_old(f["current"])
    r=f["latest_shadow"]
    if (possible and valid_old(r,f["device"]) and r["generation"]==g and r["coarse"]==value):
        mode,chosen="same-generation",r
    elif (allow_snapshot and valid_old(f["snapshot"],f["device"]) and f["snapshot"]["generation"]<g):
        mode,chosen="historical",f["snapshot"]
    else:
        mode,chosen="isolated",None
    return dict(mode=mode,read_generation=None if chosen is None else chosen["generation"],
                current_generation=g,read_value=None if chosen is None else chosen["coarse"],
                representable=possible,runtime_verified=False,writes_allowed=False)

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    f=fixture()
    current=f["current"]|dict(fine=8)
    sh=f["latest_shadow"]|dict(generation=9)
    print(json.dumps({"strict":decide(f,False),"history":decide(f,True),
        "matching":decide(f|dict(current=current,latest_shadow=sh),False)},sort_keys=True))
