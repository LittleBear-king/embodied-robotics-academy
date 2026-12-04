import json
from pathlib import Path

STEPS=("content","manifest","intent","ticket","health","confirmation")
ALTERATIONS={"manifest-missing","confirmation-wrong-scope","metadata-ambiguous"}

def freeze(f,idx):
    if type(idx) is not int or not 0<=idx<=len(STEPS):
        raise ValueError("cut")
    budget=f["initial_tickets"]
    if type(budget) is not int or not 0<=budget<=4 or type(f["old_eligible"]) is not bool:
        raise ValueError("fixture")
    s=dict(flags=set(),remaining=budget,live=False,scope=None)
    for event in STEPS[:idx]:
        if event=="ticket":
            if s["remaining"]==0:
                break
            s["remaining"]-=1
            s["live"]=True
        if event=="confirmation":
            s["scope"]=(f["candidate"],f["generation"],f["ticket"])
        s["flags"].add(event)
    return s

def inspect(f,idx,changes=()):
    mods=set(changes)
    if mods-ALTERATIONS:
        raise ValueError("alteration")
    s=freeze(f,idx)
    flags=s["flags"]
    if "manifest-missing" in mods:
        flags.discard("manifest")
    if "confirmation-wrong-scope" in mods and s["scope"] is not None:
        s["scope"]=(f["candidate"],"earlier",f["ticket"])
    matched_confirm=s["scope"]==(f["candidate"],f["generation"],f["ticket"])
    admissible={"content","manifest","intent"}<=flags
    good=admissible and {"ticket","health","confirmation"}<=flags and matched_confirm
    if "metadata-ambiguous" in mods:
        verdict="isolated"
    elif good:
        verdict="confirmed-new-paper"
    elif admissible and s["remaining"]>0:
        verdict="trial-eligible-paper"
    elif f["old_eligible"]:
        verdict="protected-old-paper"
    else:
        verdict="isolated"
    return dict(verdict=verdict,remaining=s["remaining"],health_seen="health" in flags,
                live_after=False,board="not-tested")

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    f=fixture()
    print(json.dumps({i:inspect(f,i) for i in range(7)},sort_keys=True))
