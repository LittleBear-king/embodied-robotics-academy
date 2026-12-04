import json
from pathlib import Path

AUTHORS={"begin":"trial-controller","health":"witness","confirm":"confirm-controller",
         "publish":"release-controller","fail":"trial-controller"}
FIELDS=("target","delivery","ticket","candidate")

def run(f,rows):
    if type(f["fallback_qualified"]) is not bool:
        raise ValueError("fallback")
    phase="idle"
    active="A"
    history=[]
    for r in rows:
        k=r.get("step")
        if k not in AUTHORS or r.get("role")!=AUTHORS[k] or any(r.get(a)!=f[a] for a in FIELDS):
            history.append("ignored")
            continue
        if phase in ("rollback","isolated","published"):
            history.append("closed")
            continue
        if k=="fail":
            phase="rollback" if f["fallback_qualified"] else "isolated"
            history.append(phase)
        elif k=="publish" and phase=="confirmed":
            active="B"
            phase="published"
            history.append("published")
        elif (k,phase)==("begin","idle") or (k,phase)==("health","trial") or (k,phase)==("confirm","health-seen"):
            phase={"begin":"trial","health":"health-seen","confirm":"confirmed"}[k]
            history.append(phase)
        else:
            history.append("not-eligible")
    running="B-trial" if phase in ("trial","health-seen","confirmed") else (
        "unavailable" if phase=="isolated" else active)
    return dict(active=active,phase=phase,selection=running,history=history,actual_run=False)

def card(f,k):
    return dict(**{i:f[i] for i in FIELDS},role=AUTHORS[k],step=k)

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    f=fixture()
    words={"early-failure":["begin","health","fail","confirm","publish"],
           "confirmed-without-publish":["begin","health","confirm"],
           "success":["begin","health","confirm","publish"],
           "late-failure":["begin","health","confirm","publish","fail"]}
    print(json.dumps({name:run(f,[card(f,k) for k in seq]) for name,seq in words.items()},sort_keys=True))
