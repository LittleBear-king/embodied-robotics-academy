from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

NAMES = {"receipt.json", "trace.json"}


def freeze(data):
    return (json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")


def stage(directory, receipt, trace):
    directory.joinpath("receipt.json").write_bytes(freeze(receipt))
    directory.joinpath("trace.json").write_bytes(freeze(trace))


def manifest(receipt, trace):
    return dict(zip(("receipt.json","trace.json"), (sha256(freeze(x)).hexdigest() for x in (receipt,trace))))


def review(directory, reference):
    files = {p.name: p for p in directory.iterdir()}
    if set(files) != NAMES or any(p.is_symlink() or not p.is_file() for p in files.values()):
        return "inventory", None
    source = {name: files[name].read_bytes() for name in sorted(NAMES)}
    wrong = [name for name, blob in source.items() if sha256(blob).hexdigest() != reference[name]]
    if wrong:
        return "digest", wrong
    r = json.loads(source["receipt.json"])
    t = json.loads(source["trace.json"])
    if t["round"] != r["round"] or r["target"] != "paper-only":
        return "identity", None
    if sum(t["charges"]) > r["limit"]:
        return "budget", None
    if sorted(t["queue"]) != sorted(t["released"]) or len(set(t["queue"])) != len(t["queue"]):
        return "ledger", None
    history = {}
    for key, value in t["attempts"]:
        if value != t["intent"] or (key in history and history[key] != value):
            return "intent", None
        history.setdefault(key, value)
    if set(t["open"]) != {"target-run","recovery"}:
        return "open-items", None
    return "paper-capstone", {"used":sum(t["charges"]), "effects":len(history), "open":t["open"]}


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    d = load()
    r, t = d["receipt"], d["trace"]
    ref = manifest(r,t)
    for name, patch in d["modes"].items():
        with TemporaryDirectory(prefix="la100-paper-") as fresh:
            root = Path(fresh)
            stage(root,r,dict(t, **patch))
            status, data = review(root,ref)
            print(f"{name}: {status}; names={sorted(p.name for p in root.iterdir())}; detail={data}")
