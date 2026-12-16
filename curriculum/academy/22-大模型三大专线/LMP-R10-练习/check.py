BASE = ((10, "a"), (20, "b"))
LOCAL = dict(BASE)
ANCHOR = ("exercise-epoch", BASE)

def audit(payload, manifest, anchor):
    current = dict(payload)
    local = len(current) == len(payload) and current == manifest
    if anchor is None or anchor[0] != "exercise-epoch":
        anchored = "unknown"
    else:
        anchored = "yes" if payload == anchor[1] else "no"
    return ("yes" if local else "no") + "/" + anchored

changed = ((10, "c"), (20, "b"))
one = ((10, "a"),)
cases = (
    ("valid", BASE, LOCAL, ANCHOR),
    ("no_anchor", BASE, LOCAL, None),
    ("wrong_scope", BASE, LOCAL, ("next-epoch", BASE)),
    ("content_drift", changed, LOCAL, ANCHOR),
    ("local_agree", changed, dict(changed), ANCHOR),
    ("order_drift", BASE[::-1], LOCAL, ANCHOR),
    ("missing_slot", one, dict(one), ANCHOR),
    ("duplicate_slot", BASE + (BASE[0],), LOCAL, ANCHOR),
)
for name, payload, manifest, anchor in cases:
    print(f"{name}={audit(payload, manifest, anchor)}")
