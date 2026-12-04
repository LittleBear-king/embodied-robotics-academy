import json
from pathlib import Path


def review(c, rows):
    for scope, generation, name, tick, cost in rows:
        if scope != c["scope"] or generation != c["round"]:
            return "wrong-scope", (), ()
    names = [r[2] for r in rows]
    if names != c["ids"][:len(names)]:
        return "bad-steps", (), ()
    tick = c["open"]
    used = 0
    history = []
    for _, _, name, observed, charge in rows:
        if observed < tick:
            return "reversed", tuple(history), ()
        tick = observed
        used += charge
        history.append(used)
        failed = tuple(key for key, bad in (("deadline", observed > c["deadline"]), ("budget", used > c["budget"])) if bad)
        if failed:
            return "reject", tuple(history), failed
    return ("paper-within" if names == c["ids"] else "pending"), tuple(history), ()


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    data = load()
    for mode, patch in data["modes"].items():
        rows = [[*r[:4], patch.get(r[2], r[4])] for r in data["events"]]
        result, cumulative, failed = review(data["contract"], rows)
        print(f"{mode}: {result} supplied-ticks={[r[3] for r in rows]} cumulative={cumulative} failed={failed}")
