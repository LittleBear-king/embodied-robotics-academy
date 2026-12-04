import json
from pathlib import Path

def evaluate(policy,receipt):
    if type(receipt["visible"]) is not bool or receipt["lookup"] not in ("found","null","failed"):
        raise ValueError("receipt")
    if not receipt["visible"]:
        return "object-unconfirmed"
    if receipt["lookup"]!="found" or receipt["name"]!=policy["name"]:
        return "symbol-unconfirmed"
    if receipt["generation"]!=policy["generation"]:
        return "foreign-generation"
    if (any(type(receipt[k]) is not int or receipt[k]!=policy[k] for k in ("version","size"))
            or receipt["convention"]!=policy["convention"]):
        return "abi-block"
    warm=receipt["warm"]
    if not isinstance(warm,list) or len(warm)!=2 or not all(type(x) is int for x in warm):
        return "warm-unconfirmed"
    return "paper-accept" if warm==[policy["request"],policy["reply"]] else "warm-block"

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    f=fixture()
    for n,row in f["modes"].items():
        print(n,row["lookup"],evaluate(f["policy"],row))
