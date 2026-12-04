import json
from pathlib import Path

PASS, REJECT, UNKNOWN = "pass", "reject", "unknown"

def normalize(card):
    s, n, level = card["schema"], card["offset"], card["level"]
    ext, binding = card["extension"], card["binding"]
    if type(s) is not int or s not in (1,2):
        return REJECT, None
    if card["unit"] != {1:"deci",2:"milli"}[s]:
        return REJECT, None
    if type(ext) is not bool or (s == 1 and ext):
        return REJECT, None
    if n is not None and (type(n) is not int or abs(n) > {1:900, 2:90000}[s]):
        return REJECT, None
    if type(level) is not int or not 1 <= level <= {1:4,2:100}[s]:
        return REJECT, None
    if binding is None:
        return UNKNOWN, None
    if binding is not True:
        return REJECT, None
    return PASS, (n if n is None or s == 2 else n*100, level if s == 2 else level*25, ext)

def matrix(card):
    state, canonical = normalize(card)
    if state != PASS:
        return dict.fromkeys(("old-native","old-export","new-read","old-rewrite"), state)
    n, level, ext = canonical
    exact = (n is None or n % 100 == 0) and level % 25 == 0 and not ext
    old_native = PASS if card["schema"] == 1 else REJECT
    return {
        "old-native":old_native, "old-export":PASS if exact else REJECT,
        "new-read":PASS, "old-rewrite":old_native
    }

def release(required, evidence):
    if type(evidence) is not dict or set(evidence)-set(required):
        return REJECT
    values = [evidence.get(key) for key in required]
    if any(v is not None and v is not False and v is not True for v in values):
        return REJECT
    if any(v is False for v in values):
        return REJECT
    if all(v is True for v in values):
        return PASS
    return UNKNOWN

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def main():
    f = fixture()
    print(json.dumps({"matrix":{c["id"]:matrix(c) for c in f["cards"]},
                      "release":[release(f["release"],dict(zip(f["release"],xs))) for xs in
                                 ((True,True,True,None),(True,True,True,True),(True,True,False,True))]},
                     sort_keys=True))

if __name__ == "__main__":
    main()
