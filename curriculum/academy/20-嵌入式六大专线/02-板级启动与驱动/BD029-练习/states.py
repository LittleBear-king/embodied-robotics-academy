"""Paper checkpoints, never reads device, OS or debug interfaces."""

STAGES = {"pre": "app", "sleep": "pm", "post": "app"}


def check(run, mode, cards):
    if mode not in ("standalone", "debug"):
        raise ValueError("unrecognised classroom mode")
    seen = {stage: set() for stage in STAGES}
    for scope, condition, stage, role, ready, route, owner in cards:
        if scope != run or condition != mode or ready is not True:
            continue
        if stage in STAGES and role == STAGES[stage]:
            seen[stage].add((route, owner))

    def compare(stage, rows):
        if not rows:
            return "missing"
        if len(rows) != 1:
            return "conflict"
        (route, owner), = rows
        target = (("idle", {"standalone": "none", "debug": "diagnostic"}[mode])
                  if stage == "sleep" else ("function", "application"))
        values = (route, owner)
        known = tuple((v, expected) for v, expected in zip(values, target) if v is not None)
        if any(v != expected for v, expected in known):
            return "mismatch"
        return "matches" if len(known) == len(values) else "partial"

    return tuple((stage, compare(stage, rows)) for stage, rows in seen.items())
