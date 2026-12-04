import json
from pathlib import Path

FAMILIES = {"sysv-msg", "sysv-sem", "sysv-shm", "posix-mq"}

def review(model, query):
    view, scope, family, name, actor, action = query
    if family not in FAMILIES:
        return "out-of-model", ()
    if view not in model["views"]:
        return "unknown-view", ()
    if scope != model["views"][view]:
        return "wrong-scope", ()
    rows = [r for r in model["objects"] if r[:3] == [scope, family, name]]
    if len(rows) != 1:
        return ("ambiguous" if rows else "not-observed"), ()
    _, _, _, instance, owner, rights = rows[0]
    if action == "lookup":
        return "found", (instance,)
    if action == "inspect":
        return ("model-allowed" if actor == owner or actor in rights else "model-denied"), (instance,)
    return "unknown-action", (instance,)

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    data = fixture()
    for name, query in data["queries"].items():
        print(name,*review(data,query))
