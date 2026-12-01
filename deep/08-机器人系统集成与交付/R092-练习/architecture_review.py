"""R092 fair evidence table, no real robot or scheduling commands."""
import json
from pathlib import Path

OPTIONS=("central","layered")
WINDOWS=("normal","one_task_pauses","clock_offset")


def number(x):
    if type(x) is not int or x<0:
        raise ValueError("invalid paper latency")
    return x


def decide(packet):
    if packet["scope"]!="synthetic_architecture_only":
        raise ValueError("wrong evidence scope")
    c=packet["contract"]
    if set(c)!={"normal_max","degraded_max","require_local_recovery"} or c["require_local_recovery"] is not True:
        raise ValueError("paper safety condition missing")
    ordinary,stress=map(number,(c["normal_max"],c["degraded_max"]))
    if ordinary<=0 or stress<ordinary:
        raise ValueError("invalid declared comparison thresholds")
    seen=set()
    failures={k:[] for k in OPTIONS}
    for item in packet["observations"]:
        case=item["scenario"]
        if case not in WINDOWS or case in seen or set(item)!={"scenario",*OPTIONS}:
            raise ValueError("unfair, missing counterpart, or repeated scenario")
        seen.add(case)
        for option in OPTIONS:
            z=item[option]
            if set(z)!={"latency","recovered"} or type(z["recovered"]) is not bool:
                raise ValueError("incomplete candidate evidence")
            if number(z["latency"])>(ordinary if case=="normal" else stress):
                failures[option].append(f"{case}:latency")
            if case!="normal" and not z["recovered"]:
                failures[option].append(f"{case}:recovery")
    if seen!=set(WINDOWS):
        raise ValueError("incomplete scenario coverage")
    passing=[a for a in OPTIONS if not failures[a]]
    result=("pause_no_candidate" if not passing else
            ("both_fit_need_declared_tie_break" if len(passing)==2 else "study_"+passing[0]))
    return {"status":result,"exclusions":{k:sorted(v) for k,v in failures.items()},
            "exit_condition":"pause_if_required_case_missing_or_new_violation",
            "real_deployment":False}


if __name__=="__main__":
    packet=json.loads(Path(__file__).with_name("scenarios.json").read_text())
    print(json.dumps(decide(packet),ensure_ascii=False,sort_keys=True))
