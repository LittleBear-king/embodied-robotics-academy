"""Synthetic identity comparison only; no devices, configuration or approval."""
from dataclasses import dataclass, replace
import hashlib
import json

RULES = {
    "electrical_zero": ("rotor", "board", "firmware"),
    "conversion": ("gearset", "firmware"),
    "output_reference": ("output_frame", "board", "firmware"),
    "backlash_evidence": ("gearset", "output_frame", "assembly"),
    "position_proof": ("@electrical_zero", "@conversion", "@output_reference", "@backlash_evidence"),
}
PARTS = {"rotor", "board", "firmware", "gearset", "output_frame", "assembly"}


@dataclass(frozen=True)
class Artifact:
    name: str
    bindings: dict
    payload: str
    digest: str


def digest(name, bindings, payload):
    body = json.dumps([name, bindings, payload], sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(body.encode()).hexdigest()


def demo():
    identities = dict(rotor="rotor:R1", board="board:B1", firmware="fw:F1",
                      gearset="gear:G1", output_frame="frame:O1", assembly="assembly:A1")
    artifacts = {}
    for name, rule in RULES.items():
        bindings = {k: artifacts[k[1:]].digest if k.startswith("@") else identities[k] for k in rule}
        payload = "synthetic:" + name
        artifacts[name] = Artifact(name, bindings, payload, digest(name, bindings, payload))
    return identities, artifacts


def verdict(identities, artifacts):
    if set(identities) != PARTS or any(not isinstance(x, str) or not x for x in identities.values()):
        raise ValueError("incomplete or invalid identity set")
    results = {}
    for name, keys in RULES.items():
        art = artifacts.get(name)
        if art is None:
            results[name] = ("missing", ())
            continue
        if (art.name != name or set(art.bindings) != set(keys) or
                digest(art.name, art.bindings, art.payload) != art.digest):
            results[name] = ("invalid_record", ())
            continue
        differences = []
        for k in keys:
            if k.startswith("@"):
                upstream = k[1:]
                if results[upstream][0] != "match" or art.bindings[k] != artifacts[upstream].digest:
                    differences.append(k)
            elif identities[k] != art.bindings[k]:
                differences.append(k)
        results[name] = ("review_required", tuple(differences)) if differences else ("match", ())
    return results


if __name__ == "__main__":
    owned, records = demo()
    print("PAPER IDENTITY COMPARISON. No approval.")
    for part in (None, "rotor", "gearset", "board"):
        active = dict(owned, **{part: "synthetic:new"} if part else {})
        print(part, verdict(active, records))
    record = records["conversion"]
    print("changed bytes:", verdict(owned, dict(records, conversion=replace(record, payload="changed"))))
