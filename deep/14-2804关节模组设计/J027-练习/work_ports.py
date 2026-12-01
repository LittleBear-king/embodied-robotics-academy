"""Synthetic mechanical two-port work; not a motor test or production limit."""
from fractions import Fraction as Q

FWD = ((0, ".4", 0, ".1", "1.2", "-3.84"),)
REV = ((0, "-.4", 0, "-.1", ".08", "-.8"),)
THRESHOLD = Q(".01")


def audit(steps, delta_stored="0", energy_floor=THRESHOLD, stored_tol="0"):
    """Rows: two motor positions, two output positions, external mean torques.
    
    Positions [rad], torques [Nm], storage change & thresholds [J].
    The torque represents a constant effective value over each synchronized step.
    None for delta_stored means no energy storage evidence.
    """
    floor, tol = Q(energy_floor), Q(stored_tol)
    if floor <= 0 or tol < 0:
        raise ValueError("invalid thresholds")
    if not steps:
        return {"status":"empty_interval"}
    wm = wo = Q(0)
    dm = do = False
    end = None
    for ma, mb, oa, ob, mt, ot in (tuple(map(Q, r)) for r in steps):
        if end is not None and (ma, oa) != end:
            return {"status":"incomplete_or_discontinuous"}
        end = mb, ob
        dm |= ma != mb
        do |= oa != ob
        wm += mt * (mb-ma)
        wo += ot * (ob-oa)
    data = {"wm":wm, "wo":wo, "efficiency":None}
    if not (dm and do):
        return data | {"status":"no_two_port_motion"}
    if delta_stored is None:
        return data | {"status":"storage_unknown"}
    de = Q(delta_stored)
    loss = wm + wo - de
    data |= {"loss":loss}
    if loss < 0:
        return data | {"status":"negative_passive_residual"}
    if abs(de) > tol:
        return data | {"status":"storage_change_not_steady"}
    if wm >= floor and wo < 0:
        direction, supply, receive = "forward", wm, -wo
    elif wo >= floor and wm < 0:
        direction, supply, receive = "reverse", wo, -wm
    else:
        return data | {"status":"no_valid_transfer_interval"}
    if receive > supply:
        return data | {"status":"port_ratio_above_one"}
    return data | {"status":direction, "efficiency":receive/supply}


def main():
    for name, data, stored in (
        ("motoring", FWD,"0"), ("backdrive", REV,"0"),
        ("holding", ((0,0,0,0,0,"-.5"),),"0"), ("unknown_storage", REV,None),
        ("released_energy", ((0,"-.4",0,"-.1",".3","-.8"),),"-.05"),
        ("bad_sign", ((0,"-.4",0,"-.1","-.08","-.8"),),"0"),
    ):
        result = audit(data, stored)
        print(name, {k:float(x) if isinstance(x, Q) else x for k,x in result.items()})


if __name__ == "__main__":
    main()
