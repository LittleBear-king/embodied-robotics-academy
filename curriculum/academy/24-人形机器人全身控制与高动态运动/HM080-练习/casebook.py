"""Evidence accounting for a synthetic offline argument; no run or authorization."""
from dataclasses import dataclass, replace
import numpy as np

KEYS = ("near_contact", "loss_of_balance", "recovery_evidence", "model_exit")
EPOCH = "toy-v1"

@dataclass(frozen=True)
class Note:
    scenario: str
    log: bool = True
    version: str = EPOCH
    bounds: bool = True
    agrees: bool = True
    scope: str = "simulation"

FULL = tuple(Note(k) for k in KEYS)
PACKS = {
    "complete_sim": FULL,
    "missing_log": (replace(FULL[0], log=False), *FULL[1:]),
    "missing_case": FULL[:-1],
    "wrong_version": (*FULL[:-1], replace(FULL[-1], version="toy-v0")),
    "missing_bound": (FULL[0], replace(FULL[1], bounds=False), *FULL[2:]),
    "counterexample": (*FULL[:2], replace(FULL[2], agrees=False), FULL[3]),
    "refute_and_missing": (replace(FULL[0], log=False), FULL[1], replace(FULL[2], agrees=False)),
    "unverified_field_tag": (*FULL[:3], replace(FULL[3], scope="field")),
}
EXPECTED = {
    "complete_sim": ("simulation_only", KEYS, (), (), ()),
    "missing_log": ("blocked", KEYS[1:], (KEYS[0],), (), ()),
    "missing_case": ("blocked", KEYS[:3], (KEYS[3],), (), ()),
    "wrong_version": ("rejected", KEYS[:3], (), (KEYS[3],), ()),
    "missing_bound": ("blocked", (KEYS[0], *KEYS[2:]), (KEYS[1],), (), ()),
    "counterexample": ("refuted", (KEYS[0], KEYS[1], KEYS[3]), (), (), (KEYS[2],)),
    "refute_and_missing": ("refuted", (KEYS[1],), (KEYS[0], KEYS[3]), (), (KEYS[2],)),
    "unverified_field_tag": ("rejected", KEYS[:3], (), (KEYS[3],), ()),
}

def require(condition, detail):
    if not condition:
        raise RuntimeError(detail)

def validate(notes):
    mapping = {x.scenario: x for x in notes}
    if len(mapping) != len(notes) or not mapping.keys() <= set(KEYS):
        raise ValueError("duplicate or unexpected scenario")
    return mapping

def reference(mapping):
    supported, blocked, rejected, refuted = [], [], [], []
    for key in KEYS:
        n = mapping.get(key)
        if n is None:
            blocked.append(key)
        elif n.scope != "simulation" or n.version != EPOCH:
            rejected.append(key)
        elif not n.log or not n.bounds:
            blocked.append(key)
        elif not n.agrees:
            refuted.append(key)
        else:
            supported.append(key)
    top = "rejected" if rejected else "refuted" if refuted else "blocked" if blocked else "simulation_only"
    return (top, *map(tuple, (supported, blocked, rejected, refuted)))

def modern(mapping):
    cols = []
    for key in KEYS:
        n = mapping.get(key)
        cols.append((n is not None,
                     n is not None and n.scope == "simulation" and n.version == EPOCH,
                     n is not None and n.log and n.bounds,
                     n is not None and n.agrees))
    present, identity, trace, outcome = np.array(cols, dtype=bool).T
    rejected = present & ~identity
    blocked = ~present | (identity & ~trace)
    refuted = identity & trace & ~outcome
    supported = identity & trace & outcome
    require(np.all(np.sum((supported, blocked, rejected, refuted), axis=0) == 1), "not partition")
    labels = ("rejected", "refuted", "blocked", "simulation_only")
    flags = (np.any(rejected), np.any(refuted), np.any(blocked), np.all(supported))
    top = next(label for label, selected in zip(labels, flags, strict=True) if selected)
    return (top, *(tuple(key for key, selected in zip(KEYS, mask, strict=True) if selected)
                   for mask in (supported, blocked, rejected, refuted)))

def main():
    for name, notes in PACKS.items():
        mapping = validate(notes)
        result = modern(mapping)
        require(result == reference(mapping) == EXPECTED[name], name)
        decision, support, missing, reject, refute = result
        fmt = lambda keys: ",".join(keys) or "-"
        print(f"{name} {decision} support:{fmt(support)} missing:{fmt(missing)} reject:{fmt(reject)} refute:{fmt(refute)} field:not_assessed")
    for bad in ((FULL[0], FULL[0]), (Note("unknown"),)):
        try:
            validate(bad)
        except ValueError:
            continue
        raise RuntimeError("invalid ledger accepted")
    print("checks=required_scenarios,trace,bounds,identity,refutation,field_boundary")

if __name__ == "__main__":
    main()
