"""J080 paper delivery boundary. Nothing here authorizes operations."""
import math
import json
from pathlib import Path


def direction(data):
    c = data["command"]
    g = data["ratio"]
    v = data["joint_velocity"]
    if not all(map(math.isfinite,(c,g,v))) or g == 0:
        raise ValueError("invalid direction input")
    f = min(.3,max(-.3,min(.5,max(-.5,c))))
    tau = g*f
    return {"state":"matched_scope","torque":tau,"power":tau*v}


def thermal_history(data):
    start, ambient, power = (data[k] for k in ("start","ambient","heat_power"))
    if not all(map(math.isfinite,(start,ambient,power))) or power < 0:
        raise ValueError("invalid thermal history")
    half = lambda t,p: .5*(t+ambient+3*p)
    return {"state":"matched_scope",
            "heat_first_final":half(half(start,power),0),
            "heat_last_final":half(half(start,0),power)}


def middle_collision(data):
    ordered = [data[k] for k in ("endpoint_1","middle","endpoint_2")]
    if not all(map(math.isfinite,ordered)):
        raise ValueError("invalid clearance observation")
    for deg, gap in zip((0,30,60),ordered):
        if gap < 0:
            return {"state":"blocked_intersection","witness_degrees":deg}
    return {"state":"blocked_no_continuous_proof"}


def missing_evidence(data):
    if data != {"real_hardware_evidence":False}:
        raise ValueError("this paper gate cannot accept a claimed hardware authorization")
    return {"state":"blocked_missing_evidence"}


RUNNERS = {"direction":direction,"thermal_history":thermal_history,
           "middle_collision":middle_collision,"missing_evidence":missing_evidence}


def same(expected, observed):
    if set(expected)!=set(observed):
        return False
    for k, value in expected.items():
        if type(value) in (int,float) and type(observed[k]) in (int,float):
            if not math.isclose(value,observed[k],rel_tol=0,abs_tol=1e-10):
                return False
        elif type(value) is not type(observed[k]) or value!=observed[k]:
            return False
    return True


def evaluate(packet):
    if set(packet) != {"scope","cases"} or packet["scope"]!="synthetic_training_only":
        raise ValueError("wrong gate scope")
    cases=packet["cases"]
    names = [item["name"] for item in cases]
    if len(names)!=len(set(names)) or set(names)!=set(RUNNERS):
        raise ValueError("case set missing, duplicate or unknown")
    results=[]
    for case in cases:
        if set(case)!={"name","input","expected"}:
            raise ValueError("unexpected case shape")
        name = case["name"]
        observed = RUNNERS[name](case["input"])
        results.append({"name":name,"matches_reference":same(case["expected"],observed),**observed})
    matched = all(row["matches_reference"] for row in results)
    return {"scope":packet["scope"],"synthetic_suite": "matched" if matched else "regression_detected",
            "real_robot":"not_authorized","cases":sorted(results,key=lambda row:row["name"])}


if __name__=="__main__":
    d = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    report = evaluate(d)
    print(json.dumps(report,sort_keys=True,ensure_ascii=False))
    raise SystemExit(0 if report["synthetic_suite"]=="matched" else 1)
