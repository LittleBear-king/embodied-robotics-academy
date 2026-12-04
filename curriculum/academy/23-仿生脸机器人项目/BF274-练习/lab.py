"""Paper-only arbitration of an exclusive mouth and an additive eyebrow."""
import argparse
import csv
from fractions import Fraction
from pathlib import Path
from dataclasses import dataclass

@dataclass(frozen=True)
class Request:
    actor: str
    priority: int
    value: int
    gate: str = "yes"

# Identify contracts independently of the numerical weights.
DATA = (
    ("close_beats_open", "mouth", (Request("speech",9,0),Request("style",2,8)), ("decide","0","speech")),
    ("equal_priority_conflict", "mouth", (Request("speech",7,0),Request("style",7,8)), ("conflict","","")),
    ("rate_not_weight", "mouth", (Request("speech",2,0),Request("style",1,8)), ("decide","0","speech")),
    ("unverified_close", "mouth", (Request("speech",9,0,"unknown"),Request("style",2,8)), ("unverified","","")),
    ("ineligible_close", "mouth", (Request("speech",9,0,"no"),Request("style",2,8)), ("decide","8","style")),
    ("no_mouth_request", "mouth", (), ("no_decision","","")),
    ("equal_compatible_mouth", "mouth", (Request("speech",4,0),Request("style",4,0)), ("decide","0","speech;style")),
    ("compatible_brows", "brow", (Request("focus",9,2),Request("style",2,3)), ("sum","5","focus;style")),
    ("opposing_brows", "brow", (Request("focus",9,2),Request("style",2,-2)), ("sum","0","focus;style")),
    ("saturating_brows", "brow", (Request("focus",9,5),Request("style",2,4)), ("clamp","6","focus;style")),
    ("sum_before_clamp", "brow", (Request("focus",9,6),Request("style",2,4),Request("cue",1,-4)), ("sum","6","cue;focus;style")),
    ("unknown_brow", "brow", (Request("focus",9,2,"unknown"),Request("style",2,3)), ("unverified","","")),
    ("ineligible_brow", "brow", (Request("focus",9,2,"no"),Request("style",2,3)), ("sum","3","style")),
    ("no_brow_request", "brow", (), ("no_decision","","")),
)

def decide(channel, requests):
    if any(a.gate == "unknown" for a in requests):
        return "unverified", "", "", ""
    enabled = [a for a in requests if a.gate == "yes"]
    if not enabled:
        return "no_decision", "", "", ""
    if channel == "mouth":
        tier = max(a.priority for a in enabled)
        top = [a for a in enabled if a.priority == tier]
        values = {a.value for a in top}
        if len(values) > 1:
            return "conflict", "", "", ""
        return "decide", str(values.pop()), ";".join(sorted(a.actor for a in top)), ""
    total = sum(a.value for a in enabled)
    bounded = max(-6,min(6,total))
    return ("sum" if bounded == total else "clamp", str(bounded),
            ";".join(sorted(a.actor for a in enabled)), str(total))

def bad_baselines(requests):
    if not requests:
        return "", "", ""
    # Two defective policies that do not consume gate status or channel contract.
    total = sum(a.priority for a in requests)
    return (str(Fraction(sum(a.priority*a.value for a in requests), total)),
            str(max(requests,key=lambda a:a.priority).value),
            str(Fraction(sum(a.value for a in requests),len(requests))))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path)
    out=p.parse_args().new_dir
    inputs, decisions = [], []
    for name, channel, req, expected in DATA:
        result = decide(channel, req)
        if result[:3] != expected or decide(channel, tuple(reversed(req))) != result:
            raise RuntimeError((name,result))
        decisions.append((name, channel, *result, *bad_baselines(req)))
        inputs.extend((name,channel,k,r.actor,r.priority,r.value,r.gate)
                      for k,r in enumerate(req))
    if out:
        out.mkdir()
        for filename,headers,rows in (
            ("inputs.csv","case,channel,index,actor,priority,value,gate",inputs),
            ("decisions.csv","case,channel,status,result,sources,raw_sum,blind_weighted,blind_top,blind_mean",decisions),
        ):
            with (out/filename).open("x",encoding="utf-8",newline="") as f:
                w=csv.writer(f,lineterminator="\n")
                w.writerow(headers.split(","))
                w.writerows(rows)
    print(f"{len(DATA)} synthetic cases; {len(inputs)} requests; reversed order checked")
if __name__=="__main__":
    main()
