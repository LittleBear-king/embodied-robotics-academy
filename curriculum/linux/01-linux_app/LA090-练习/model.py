import json
from pathlib import Path


def review(c, row):
    if row.get("round") is None:
        return "hold", [], ["round"]
    if row["round"] != c["round"]:
        return "reject", ["round"], []
    failed, missing = [], []

    def gate(key, value, check):
        if value is None:
            missing.append(key)
        elif not check(value):
            failed.append(key)

    gate("rights", row.get("rights"), lambda a: a == ["read"])
    gate("effect", row.get("decision"), lambda a: a == "deny")
    gate("event", row.get("event"), lambda a: a == {"result": "restored"})
    gate("readiness", row.get("readiness"), lambda a: len(a) == 3 and a == sorted(a) and a[-1] <= c["deadline"])
    gate("limits", row.get("limits"), lambda a: a == [8, 8, 8])
    times, cpu = row.get("elapsed"), row.get("cpu")
    gate("clock", None if times is None or cpu is None else (times, cpu),
         lambda a: 0 <= a[1][1] - a[1][0] <= min(c["budget"], a[0][1] - a[0][0]))
    gate("overhead", row.get("overhead"), lambda a: len(a) == 3 and max(a) <= c["overhead"])
    gate("tail", row.get("tail"), lambda a: len(a) == 3 and sorted(a)[1] <= c["tail_limit"])
    gate("rollback", row.get("rollback"), lambda a: len(a) == 4 and a == sorted(a) and a[-1] <= c["deadline"])
    gate("compatible", row.get("compatible"), lambda a: a is True)
    ledger = row.get("ledger")
    if ledger is None:
        missing.append("ledger")
    else:
        keys = [key for key, _ in ledger]
        if len(keys) != len(set(keys)) or any(key not in c["ids"] or state not in ("done", "handed") for key, state in ledger):
            failed.append("ledger")
        if set(c["ids"]) - set(keys):
            missing.append("ledger")
    return ("reject" if failed else "hold" if missing else "paper-accept"), failed, missing


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    d = load()
    for name, patch in d["modes"].items():
        row = dict(d["base"], **patch)
        result, failed, missing = review(d["contract"], row)
        counts = tuple(sum(x[1] == status for x in row["ledger"]) for status in ("done", "handed"))
        print(f"{name}: {result}; counts={counts} readiness={row['readiness'][-1]} rollback={row['rollback'][-1]} failed={failed} missing={missing}")
