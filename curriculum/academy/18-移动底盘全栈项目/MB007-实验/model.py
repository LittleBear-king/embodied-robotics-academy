import json
from pathlib import Path

FIELDS = {"delivery":("goal","receipt"),"yield":("entries","reservation"),
          "revoke":("old_activity","closed")}
LIMITS = {"goal":(295,305),"entries":(0,0),"old_activity":(0,0)}


def compare(row):
    if type(row) is not dict or set(row) != {"kind","cards"}:
        raise ValueError("scenario schema")
    kind, cards = row["kind"],row["cards"]
    if type(kind) is not str or kind not in FIELDS or type(cards) is not list:
        raise ValueError("scenario shape")
    bands = {k:set() for k in FIELDS[kind]}
    excluded = []
    for i, item in enumerate(cards):
        if type(item) is not list or len(item) != 4:
            raise ValueError("evidence shape")
        task, window, field, val = item
        if (task not in ("T","U") or window not in ("W","V") or type(field) is not str or field not in bands):
            raise ValueError("field schema")
        if field in LIMITS:
            cap = 400 if field=="goal" else 10
            if (type(val) is not list or len(val)!=2 or any(type(v) is not int for v in val)
                    or not 0<=val[0]<=val[1]<=cap):
                raise ValueError("interval schema")
            lo,hi = LIMITS[field]
            label = ("supports" if lo<=val[0] and val[1]<=hi else
                     "refutes" if val[0]>hi or val[1]<lo else "uncertain")
        else:
            if val not in ("yes","no","unknown"):
                raise ValueError("witness schema")
            label = {"yes":"supports","no":"refutes","unknown":"uncertain"}[val]
        reasons = []
        if task != "T":
            reasons.append("other-task")
        if window != "W":
            reasons.append("other-window")
        if reasons:
            excluded.append([i,reasons])
        else:
            bands[field].add(label)
    states = {k:("missing" if not v else next(iter(v)) if len(v)==1 else "mixed")
              for k,v in bands.items()}
    verdict = ("paper-rejected" if "refutes" in states.values() else "paper-supported"
               if set(states.values())=={"supports"} else "paper-pending")
    return {"kind":kind,"conditions":states,"admissible_bands":{k:sorted(v) for k,v in bands.items()},
            "excluded":excluded,"verdict":verdict,"actual_test":"not-run","permits_real_action":False}


if __name__ == "__main__":
    data = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    print(json.dumps([compare(x) for x in data],sort_keys=True,indent=2))
