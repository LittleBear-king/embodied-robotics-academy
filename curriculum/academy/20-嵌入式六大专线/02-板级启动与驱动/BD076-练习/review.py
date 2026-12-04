"""Fictional logic worksheet, not a device control interface."""


def review(logical, active_low, inverted, open_drain, pullup, domain, target_low):
    if any(x is not None and type(x) is not bool
           for x in (logical,active_low,inverted,open_drain,pullup,domain,target_low)):
        raise ValueError("invalid paper witness")
    if logical is None or active_low is None or open_drain is None:
        return None,None,"unproven"
    intended_high=logical ^ active_low
    mode="float" if open_drain and intended_high else "high" if intended_high else "low"
    if domain is not True or inverted is None or (mode=="float" and pullup is not True):
        return mode,None,"unproven"
    receive_high=intended_high ^ inverted
    receiver="high" if receive_high else "low"
    if target_low is None:
        return mode,receiver,"unproven"
    actual=receive_high ^ target_low
    return mode,receiver,"agrees" if actual is logical else "contradiction"
