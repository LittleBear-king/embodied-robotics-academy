"""An offline exact version/contract witness, not an actual simulator."""
from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
import json


BASE={
    "environment_id":"SyntheticDuck-v1",
    "runtime":{"engine":"paper-integrator-1","wrapper_api":"five-field-1"},
    "model":{"fixture_id":"synthetic-mass-v1","unit":"m"},
    "timing":{"step_seconds":"1/10","repeat":2},
    "action":{"input_unit":"normalized","output_unit":"synthetic-m/s",
              "wrappers":[["scale","2"],["clip","1"]]},
    "observation":{"fields":["x","v"],"units":["m","m/s"]},
    "episode":{"end_kind":"truncated","horizon_seconds":"1"},
    "reward":{"definition":"left_time_integral_of_position","gamma":"9/10"},
}
REQUIRED={k:set(v) for k,v in BASE.items() if isinstance(v,dict)}


def complete(m):
    return bool(m.get("environment_id")) and all(
        isinstance(m.get(k),dict) and all(x in m[k] and m[k][x] is not None for x in fields)
        for k,fields in REQUIRED.items())


def digest(m):
    if not complete(m):
        raise ValueError("partial identity cannot be sealed")
    return sha256(json.dumps(m,sort_keys=True,separators=(",",":"),
                             allow_nan=False).encode()).hexdigest()


def compare(a,b):
    if not complete(a) or not complete(b):
        return "unknown-incomplete",()
    changed=tuple(sorted(k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)))
    return ("identity-diff",changed) if changed else ("same-declared-fields",())


def action(value,wrappers):
    u=F(value)
    for op,v in wrappers:
        v=F(v)
        if op=="scale":
            u*=v
        elif op=="clip" and v>0:
            u=max(-v,min(v,u))
        else:
            raise ValueError("unknown action wrapper")
    return u


def transition(step,repeat,controls):
    step=F(step)
    if step<=0 or type(repeat) is not int or repeat<=0 or not controls:
        raise ValueError("need positive exact simulation step and nonempty controls")
    t=x=r=F(0)
    for u in controls:
        u=F(u)
        for _ in range(repeat):
            r+=step*x
            x+=step*u
            t+=step
    return t,x,r


def td_target(r,gamma,v,terminal,truncated):
    if type(terminal) is not bool or type(truncated) is not bool:
        raise ValueError("state flags must be booleans")
    gamma=F(gamma)
    if not 0<=gamma<=1:
        raise ValueError("invalid discount")
    # If both flags are true, task termination controls bootstrap for this fixture.
    return F(r)+(0 if terminal else gamma*F(v))


def affine_policy(obs):
    if len(obs)!=2:
        raise ValueError("fixture policy expects two elements")
    return F(obs[0])-2*F(obs[1])


def report():
    fast=deepcopy(BASE)
    fast["timing"]["step_seconds"]="1/20"
    reorder=deepcopy(BASE)
    reorder["action"]["wrappers"].reverse()
    schema=deepcopy(BASE)
    schema["observation"]["fields"].reverse()
    schema["observation"]["units"].reverse()
    no_model=deepcopy(BASE)
    del no_model["model"]
    text=lambda xs:[str(x) for x in xs]
    return {
        "same_public_id":BASE["environment_id"]==fast["environment_id"]==reorder["environment_id"]==schema["environment_id"],
        "declared_base_digest":digest(BASE),
        "timing_compare":compare(BASE,fast),
        "wrapper_compare":compare(BASE,reorder),
        "schema_compare":compare(BASE,schema),
        "incomplete":compare(BASE,no_model),
        "position_time_rewards":{
            "base_5_commands":text(transition(F(1,10),2,[1]*5)),
            "fast_5_commands":text(transition(F(1,20),2,[1]*5)),
            "fast_matched_second":text(transition(F(1,20),2,[1]*10)),
        },
        "wrapper_orders":text(action(F(3,4),m["action"]["wrappers"]) for m in (BASE,reorder)),
        "same_shape_different_policy_input":text((affine_policy([1,2]),affine_policy([2,1]))),
        "td_target_terminal_censored_legacy":text(
            (td_target(1,F(9,10),4,True,False),td_target(1,F(9,10),4,False,True),
             F(1))),
        "scope":"pure rational counterexamples; no simulator, model execution environment, device or service",
    }


if __name__=="__main__":
    print(json.dumps(report(),ensure_ascii=False,sort_keys=True))
