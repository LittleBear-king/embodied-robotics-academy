"""Paper-only calibration applicability; no calibration, reset or device I/O."""

def review(run, assembly, schema, path, config, policy, cards):
    if policy not in ("retain", "fresh", "unknown"):
        raise ValueError("undefined classroom policy")
    if path is not True:
        return "path-unverified"
    if config is not True:
        return "configuration-unverified"
    if policy == "unknown":
        return "policy-unestablished"
    available = {epoch for epoch, physical, version, qualified in cards
                 if physical == assembly and version == schema and qualified is True}
    if run in available:
        return "current-paper-witness"
    if available and policy == "retain":
        return "prior-paper-applicable"
    return "evidence-needed"
