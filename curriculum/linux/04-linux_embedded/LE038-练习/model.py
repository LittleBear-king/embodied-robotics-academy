"""Synthetic regulator/clock budget. Reads only its paper cases file."""
from fractions import Fraction
import json
from pathlib import Path

KEYS = {"aligned","v_seen","v_allowed","parent","divisor","f_allowed","enable","settle","clock","deadline"}


def interval(value, positive=False):
    if (not isinstance(value, list) or len(value) != 2 or any(type(i) is not int for i in value)
            or not int(positive) <= value[0] <= value[1]):
        raise ValueError("invalid synthetic bounds")
    return value


def range_gate(actual, allowed):
    if actual[0] >= allowed[0] and actual[1] <= allowed[1]:
        return "pass"
    if actual[1] < allowed[0] or actual[0] > allowed[1]:
        return "fail"
    return "unknown"


def clock_range(parent, divisor, allowed):
    interval(parent, positive=True)
    interval(allowed, positive=True)
    if type(divisor) is not int or divisor <= 0:
        raise ValueError("invalid paper divisor")
    ratio = [Fraction(n, divisor) for n in parent]
    return range_gate(ratio, allowed), ratio


def timing(enable, settle, clock, deadline):
    for bounds in (enable, settle, clock):
        interval(bounds)
    if type(deadline) is not int or deadline < 0:
        raise ValueError("invalid deadline")
    power = [e+s for e,s in zip(enable,settle)]
    joint = [max(p,c) for p,c in zip(power,clock)]
    gap = [t-deadline for t in joint]
    state = "pass" if gap[1] <= 0 else "fail" if gap[0] > 0 else "unknown"
    return state, power, joint, gap


def assess(row):
    if set(row) != KEYS or (row["aligned"] is not None and type(row["aligned"]) is not bool):
        raise ValueError("invalid scenario")
    gates = dict(voltage="unknown", clock="unknown", time="unknown")
    power = joint = gap = ratio = None
    if row["aligned"] is not True:
        return dict(decision="hold", reason="identity-not-confirmed", gates=gates,
                    power=None, joint=None, gap=None, child=None)
    if row["v_seen"] is not None and row["v_allowed"] is not None:
        gates["voltage"] = range_gate(interval(row["v_seen"], True), interval(row["v_allowed"], True))
    if all(row[k] is not None for k in ("parent","divisor","f_allowed")):
        gates["clock"], frac = clock_range(row["parent"],row["divisor"],row["f_allowed"])
        ratio = list(map(str,frac))
    if all(row[k] is not None for k in ("enable","settle","clock","deadline")):
        gates["time"],power,joint,gap = timing(row["enable"],row["settle"],row["clock"],row["deadline"])
    values = set(gates.values())
    decision = "reject" if "fail" in values else "hold" if "unknown" in values else "accept"
    return dict(decision=decision, reason="computed-from-bound-evidence", gates=gates,
                power=power,joint=joint,gap=gap,child=ratio)


if __name__ == "__main__":
    packet = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for case in packet["cases"]:
        print(json.dumps(dict(name=case["name"],**assess({**packet["base"],**case["changes"]})),
                         sort_keys=True))
