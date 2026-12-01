"""R093 synthetic one-core/one-link accounting; does not measure a machine."""
from decimal import Decimal as D
from pathlib import Path
import json


def nonnegative(row,keys):
    v=tuple(row[k] for k in keys)
    if any(type(x) is not int or x<0 for x in v):
        raise ValueError("integer, nonnegative paper units required")
    return v


def group(rows,fields,layer):
    if not rows:
        raise ValueError("missing budget rows")
    seen=set()
    for r in rows:
        if r["layer"]!=layer or not r["name"] or r["name"] in seen:
            raise ValueError("unmatched observation layer or duplicate")
        seen.add(r["name"])
        yield r["name"],nonnegative(r,fields)


def budget(p):
    if p["scope"]!="synthetic_budget_only":
        raise ValueError("not a synthetic budget")
    u=D(str(p["requirements"]["cpu_fraction"]))
    b,=nonnegative(p["requirements"],("wire_bps",))
    if not u.is_finite() or not 0<u<=1 or not b:
        raise ValueError("invalid paper budget")
    cpu={k:(f*c,f*(c+e)) for k,(f,c,e) in group(
        p["tasks"],("frequency_hz","execution_us","plus_us"),"on_core_wall_segment")}
    wire={k:(8*g*f,8*(g+h)*f,8*(g+h)*(f+x))
          for k,(g,h,f,x) in group(p["flows"],("payload_b","wrap_b","frequency_hz","plus_frames_in_1s"),"toy_wire_bytes")}
    c0,c1=(sum(z[i] for z in cpu.values()) for i in (0,1))
    w0,w1,w2=(sum(z[i] for z in wire.values()) for i in (0,1,2))
    hi=D(c1)/D(10**6)
    return {"cpu_per_task_us_per_s":cpu, "wire_per_flow_bps":wire,
            "cpu_nominal":str(D(c0)/D(10**6)), "cpu_upper":str(hi),
            "payload_bps":w0,"wire_nominal_bps":w1,"wire_upper_bps":w2,
            "cpu_budget_matches":hi<=u,"wire_budget_matches":w2<=b,
            "end_to_end_deadline_proved":False,"real_measurement":False}


if __name__=="__main__":
    p=json.loads(Path(__file__).with_name("budget.json").read_text())
    print(json.dumps(budget(p),sort_keys=True,ensure_ascii=False))
