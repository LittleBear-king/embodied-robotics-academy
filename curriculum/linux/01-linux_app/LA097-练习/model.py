import hashlib
import json
from pathlib import Path


def make(recipe, run, mode):
    fields = {
        "schema":recipe["schema"], "target":recipe["target"], "epoch":recipe["epoch"],
        "payload":recipe["payload"],
    }
    if mode == "provenance-in-body":
        fields.update(workspace=run["workspace"], clock=run["clock"])
    return (json.dumps(fields, separators=(",", ":"), sort_keys=True, ensure_ascii=True) + "\n").encode("ascii")


def review(recipe, first, second, mode):
    a, b = make(recipe, first, mode), make(recipe, second, mode)
    return {
        "bytes_equal": a == b,
        "same_contract_projection": all(json.loads(a)[k] == json.loads(b)[k] for k in ("schema","target","epoch","payload")),
        "sha256": [hashlib.sha256(x).hexdigest() for x in (a,b)],
    }


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    d = load()
    for mode in d["modes"]:
        r = review(d["recipe"], *d["runs"], mode)
        print(f"{mode}: bytes-equal={r['bytes_equal']} same-contract={r['same_contract_projection']} sha256={r['sha256']}")
