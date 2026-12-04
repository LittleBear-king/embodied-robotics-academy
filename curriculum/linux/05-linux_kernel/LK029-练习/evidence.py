import json
from pathlib import Path

def review(case):
    boot, scope, episode, actor = case["target"]
    keep = [r for r in case["rows"] if tuple(r[:3]) == (boot, scope, episode)]
    foreign = len(case["rows"]) - len(keep)
    pressure = any(r[4] == "pressure" for r in keep)
    exits = [r for r in keep if r[3] == actor and r[4] == "exit"]
    victims = [r for r in keep if r[3] == actor and r[4] == "oom-victim"]
    domains = [r for r in keep if r[3] == "-" and r[4] == "oom-domain"]
    if len(exits) > 1 or len(victims) > 1 or len(domains) > 1:
        status = "ambiguous"
    elif exits and victims and domains:
        if domains[0][5] < victims[0][5] < exits[0][5]:
            status = "target-chain-observed"
        else:
            status = "bad-order"
    elif victims:
        status = "victim-report-only"
    elif domains:
        status = "domain-report-only"
    elif exits:
        status = "exit-without-attribution"
    elif pressure:
        status = "pressure-only"
    else:
        status = "no-matching-evidence"
    return status, pressure, foreign

def fixtures():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    for name, case in fixtures().items():
        print(name, *review(case))
