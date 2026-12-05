from fractions import Fraction
import json
from pathlib import Path

REGIMES = ("lifted","slip","unverified","rolling")


def interpret(card):
    if type(card) is not dict or set(card) != {"regime","wheel_window","left","right","ground_ref"}:
        raise ValueError("card schema")
    regime, window = card["regime"],card["wheel_window"]
    if regime not in REGIMES or window not in ("same","other"):
        raise ValueError("regime schema")
    if any(type(card[k]) is not int or abs(card[k])>20 for k in ("left","right")):
        raise ValueError("wheel schema")
    l,r = (Fraction(3*card[k],2) for k in ("left","right"))
    reasons = []
    if regime!="rolling":
        reasons.append({"lifted":"no-contact","slip":"known-slip","unverified":"condition-unknown"}[regime])
    if window!="same":
        reasons.append("wheel-window-mismatch")
    motion = None if reasons else {"axis_arc":str((l+r)/2),"heading_rad":str((r-l)/12)}
    ref = card["ground_ref"]
    dx = None
    state = "missing"
    if ref is not None:
        if (type(ref) is not dict or set(ref)!={"window","dx"} or ref["window"] not in ("same","other")
                or type(ref["dx"]) is not int or abs(ref["dx"])>20):
            raise ValueError("reference schema")
        state = "qualified-paper" if ref["window"]=="same" else "different-window"
        if ref["window"]=="same":
            dx = ref["dx"]
    return {"rim_equiv":[str(l),str(r)],"wheel_model":motion,"model_blockers":reasons,
            "ground_projection_given":dx,"reference_status":state,"actual_test":"not-run",
            "permits_real_action":False}


if __name__ == "__main__":
    rows = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    print(json.dumps([interpret(c) for c in rows],sort_keys=True,indent=2))
