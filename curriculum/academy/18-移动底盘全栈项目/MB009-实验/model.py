from fractions import Fraction
import json
from pathlib import Path

NAMES = ("width","track","left","right")
SCALE = {"m":1000,"cm":10,"mm":1}


def extract(card):
    if type(card) is not dict or set(card)!={"frame",*NAMES} or card["frame"] not in (None,"axle-mid"):
        raise ValueError("drawing schema")
    fields = {}
    plain = {}
    for name in NAMES:
        item = card[name]
        if item is None:
            fields[name] = {"normalized_mm":None,"source":None,"revision":None,"status":"unknown"}
            continue
        if type(item) is not list or len(item)!=5:
            raise ValueError("dimension shape")
        n,d,unit,source,rev = item
        if (type(n) is not int or type(d) is not int or not 0<n<=10000 or not 0<d<=10000
                or type(unit) is not str or unit not in SCALE
                or source not in ("paper-drawing","paper-observed","paper-assumed") or rev not in ("A","B")):
            raise ValueError("dimension schema")
        v = Fraction(n*SCALE[unit],d)
        status = ("wrong-edition" if rev!="A" else
                  "nominal-only" if source=="paper-assumed" or
                  (name in ("left","right") and source!="paper-observed") else "eligible-paper")
        fields[name] = {"normalized_mm":str(v),"source":source,"revision":rev,"status":status}
        if status=="eligible-paper":
            plain[name] = v
    geometry = "pending"
    scale = "pending"
    if card["frame"]=="axle-mid":
        if {"width","track"} <= set(plain):
            geometry = "paper-complete" if plain["width"]>plain["track"] else "geometry-conflict"
        if {"left","right"} <= set(plain):
            scale = "paper-complete"
    return {"frame":card["frame"],"fields":fields,"geometry":geometry,"wheel_scale":scale,
            "actual_calibration":"not-run","permits_real_action":False}


if __name__=="__main__":
    data = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    print(json.dumps([extract(x) for x in data],sort_keys=True,indent=2))
