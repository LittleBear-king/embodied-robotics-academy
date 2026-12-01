"""P020: deterministic synthetic point observations; no real devices or libraries."""
from collections import Counter
from dataclasses import dataclass, replace
from math import floor, inf, isfinite, sqrt
import argparse
import json

B = .06
TX = -.10
F = 100.
CX, CY = 64., 40.
K1 = .13
W, H = 128, 80


@dataclass(frozen=True)
class Packet:
    id: str
    uv: tuple
    raw_mm: int | None
    mode: str
    disparity: float | None
    support: str
    dt_ms: int


# Geometry oracle is explicit in fixed target-camera metres. target_only is a
# target-confirmed ray with no source record, not a fabricated source packet.
TRUTH = {
    "plate_near": (0., 0., 1.),
    "plate_hidden": (0., 0., 3.),
    "range_near": (-.25, -.12, 1.),
    "stereo_mid": (.352, .152, 2.),
    "stereo_far": (-.7, .3, 6.),
    "sentinel": (.13, .32, 2.),
    "left_only": (.63, -.2, 2.),
    "repeat": (-.6, -.2, 2.),
    "weak": (.4, .8, 10.),
    "bad_domain": (.65, .05, 1.),
    "stale": (-.2, .1, 1.),
    "target_only": (.20, 0., 1.),
    "outside_target": (-.71, .13, 1.),
}
# Independently hand-derived target cells for the nominal accepted marks.
TARGET_CELLS = {"plate_near": (64,40), "range_near": (39,28),
                "stereo_mid": (82,48), "stereo_far": (52,45)}
TARGET_ONLY_CELL = (84,40)
EXPERIMENTS = {
    "baseline": {},
    "principal": {"principal": 1.},
    "distortion": {"k": 0.},
    "depth_offset": {"depth_mm": 8},
    "disparity_offset": {"disp_px": .25},
    "extrinsic": {"tx_delta": .0149},
    "combined": {"principal": 1., "k":0., "depth_mm":8, "disp_px":.25, "tx_delta":.0149},
}


def make_packets():
    result = []
    for ident, (x,y,z) in TRUTH.items():
        if ident == "target_only":
            continue
        a, b = (x + .10)/z, y/z
        rad = 1. + .13*(a*a + b*b)
        # Simulate crop (12, 8), scale 1/2, and centre-aware sampling.
        u0, v0 = 100*a*rad + 64, 100*b*rad + 40
        uv = ((u0 - 12 + .5)*.5 - .5, (v0 - 8 + .5)*.5 - .5)
        mode = "stereo" if ident in ("stereo_mid","stereo_far","left_only","repeat","weak") else "range"
        raw = 0 if ident == "sentinel" else round(z * 1000) if mode == "range" else None
        support = {"left_only":"occluded", "repeat":"ambiguous"}.get(ident, "ok")
        d = 100 * .06/z if mode == "stereo" else None
        result.append(Packet(ident, uv, raw, mode, d, support, 25 if ident=="stale" else 2))
    return result


def invert(a, b, k):
    rd = sqrt(a*a + b*b)
    if rd > .73 or not isfinite(rd):
        return None
    lo, hi = 0., .80
    for _ in range(44):
        mid = (lo+hi)/2
        if mid*(1+k*mid*mid) < rd:
            lo = mid
        else:
            hi = mid
    r = (lo+hi)/2
    residual = abs(r*(1+k*r*r)-rd)
    if residual > 1e-10:
        return None
    return (a*r/rd, b*r/rd) if rd else (0., 0.)


def cell_for(p):
    x,y,z = p
    if z <= 0. or not all(isfinite(v) for v in p):
        return None
    u,v = F*x/z+CX, F*y/z+CY
    i,j = floor(u+.5),floor(v+.5)
    return (i,j) if 0<=i<W and 0<=j<H else None


def estimate(packet, *, principal=0., k=K1, depth_mm=0, disp_px=0., tx_delta=0.):
    flags = []
    if packet.dt_ms > 10:
        flags.append("time_mismatch")
    u,v = packet.uv
    ray = invert((2*(u+.5)-.5+12-CX-principal)/F, (2*(v+.5)-.5+8-CY)/F, k)
    if ray is None:
        flags.append("inverse_domain")
    if packet.mode == "range":
        raw = packet.raw_mm
        if type(raw) is not int or not 1<=raw<65535:
            flags.append("invalid_depth")
            z = None
        else:
            z = (raw+depth_mm)*.001
    else:
        if packet.support != "ok":
            flags.append(packet.support)
        d = packet.disparity + disp_px
        # Apply a symmetric uncertainty budget to the measured disparity.
        if not isfinite(d) or d<=.25:
            flags.append("weak_disparity")
            z = None
        else:
            z = F*B/d
            if (F*B/(d-.25) - z) > 2.1:
                flags.append("weak_disparity")
    if flags:
        return {"id": packet.id, "flags": flags, "point": None, "cell":None}
    a,b = ray
    point = (a*z+TX+tx_delta,b*z,z)
    cell = cell_for(point)
    if cell is None:
        flags.append("outside_target")
    return {"id":packet.id, "flags":flags, "point":point, "cell":cell}


def classify(packets, perturbation):
    rows = [estimate(p, **perturbation) for p in packets]
    winners = {}
    for row in sorted((r for r in rows if not r["flags"]),
                      key=lambda r:(r["point"][2], r["id"])):
        if row["cell"] in winners:
            row["flags"].append("covered_in_target")
        else:
            winners[row["cell"]] = row["id"]
    return sorted(rows,key=lambda r:r["id"]), winners


def audit(packets, perturbation):
    rows, winners = classify(packets, perturbation)
    by_id = {r["id"]:r for r in rows}
    comparable = {}
    for ident in TARGET_CELLS:
        r = by_id.get(ident)
        if r is None or r["point"] is None:
            continue
        delta = tuple(a-b for a,b in zip(r["point"],TRUTH[ident]))
        comparable[ident] = {"position_error_m": sqrt(sum(e*e for e in delta)),
                             "signed_delta_m": delta,
                             "published_here": winners.get(TARGET_CELLS[ident]) == ident}
    return {"source_count":len(rows), "accepted_count":len(winners),
            "flags":dict(Counter(flag for r in rows for flag in r["flags"])),
            "known_target_cells":[{"cell":v, "expected":k, "winner":winners.get(v)}
                                  for k,v in TARGET_CELLS.items()],
            "reference_target_only":{"cell":TARGET_ONLY_CELL,
                                     "winner":winners.get(TARGET_ONLY_CELL),
                                     "reason":"no_source_evidence"},
            "comparable":comparable,
            "rows":rows}


def verify(packets):
    assert len(packets)==12
    r = {k:audit(packets,v) for k,v in EXPERIMENTS.items()}
    base=r["baseline"]
    assert all(x["published_here"] and x["position_error_m"]<1e-10 for x in base["comparable"].values())
    assert base["accepted_count"]==4 and base["source_count"]==12
    assert base["flags"] == dict.fromkeys(("inverse_domain","occluded","outside_target",
                                           "covered_in_target","ambiguous","invalid_depth",
                                           "time_mismatch","weak_disparity"),1)
    assert base["reference_target_only"]["winner"] is None
    assert audit(list(reversed(packets)),{}) == base
    assert audit([p for p in packets if p.id!="plate_near"],{})["known_target_cells"][0]["winner"] == "plate_hidden"
    assert r["baseline"]["known_target_cells"][0]["winner"] == "plate_near"
    assert all(x["signed_delta_m"][0] < 0 for x in r["principal"]["comparable"].values())
    assert abs(r["extrinsic"]["comparable"]["stereo_far"]["signed_delta_m"][0]-.0149)<1e-10
    assert r["distortion"]["comparable"]["range_near"]["position_error_m"] > .0004
    assert abs(r["depth_offset"]["comparable"]["range_near"]["signed_delta_m"][2]-.008)<1e-10
    assert abs(r["disparity_offset"]["comparable"]["stereo_far"]["signed_delta_m"][2]+1.2)<1e-10
    assert r["disparity_offset"]["comparable"]["stereo_mid"]["position_error_m"] < r["disparity_offset"]["comparable"]["stereo_far"]["position_error_m"]
    assert r["combined"]["comparable"]["stereo_far"]["position_error_m"] > 1.
    broken=replace(next(p for p in packets if p.id=="left_only"),dt_ms=65)
    assert estimate(broken)["flags"]==["time_mismatch","occluded"]
    invalid=next(p for p in packets if p.id=="sentinel")
    assert estimate(invalid,depth_mm=30)["point"] is None
    return r


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--json",action="store_true")
    args=parser.parse_args()
    results=verify(make_packets())
    if args.json:
        print(json.dumps(results,indent=2,allow_nan=False))
    else:
        print("PASS: baseline cells, flags, order, unknowns, and isolated perturbations")
        for name, result in results.items():
            vals = " ".join(f"{k}:{v['position_error_m']:.5f}"
                            for k,v in result["comparable"].items())
            hit = sum(x["published_here"] for x in result["comparable"].values())
            print(f"{name} hit={hit}/4 accepted={result['accepted_count']}/12 error_m={vals}")
