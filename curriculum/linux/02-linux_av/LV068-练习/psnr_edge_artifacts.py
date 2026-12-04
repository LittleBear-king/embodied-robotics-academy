"""Compare self-authored code-value grids and independent fictional timing witnesses."""
import argparse
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import product
import json
from math import log10
import sys


class Invalid(ValueError):
    """Named contract failure, not a test harness exception."""


def need(ok, reason):
    if not ok:
        raise Invalid(reason)


@dataclass(frozen=True)
class Frame:
    pixels: tuple
    id: str = "A"
    generation: int = 7
    origin: tuple = (0,0)
    geometry: str = "integer-grid"
    component: str = "Y-code"
    code_range: tuple = (0,255)


BASE = (32,32,32,32,224,224,224,224)
EDGE = (3,4)
FLAT = (0,1,2,5,6,7)
PATTERNS = {
    "identical": (),
    "halo": ((3,-8),(4,8)),
    "away": ((1,8),(6,-8)),
    "blur": ((3,8),(4,-8)),
    "diffuse": ((0,5),(1,-5),(2,5),(5,-5),(6,5),(7,-5)),
    "shift": ((4,-192),),
}


def columns(change):
    row = list(BASE)
    for x, value in change:
        row[x] += value
    return (tuple(row),) * 4


REF = Frame(columns(()))


def validate(ref, candidate):
    need(ref.id == candidate.id, "identity_mismatch")
    need(ref.generation == candidate.generation, "generation_mismatch")
    need(ref.origin == candidate.origin and ref.geometry == candidate.geometry,
         "geometry_mismatch")
    need(ref.component == candidate.component, "component_mismatch")
    need(ref.code_range == candidate.code_range, "range_contract_mismatch")
    need(len(ref.pixels) == len(candidate.pixels) == 4 and
         all(len(r)==8 for f in (ref,candidate) for r in f.pixels), "shape_mismatch")
    bottom, top = ref.code_range
    need(type(bottom) is int and type(top) is int and bottom < top, "range_contract_mismatch")
    need(all(type(z) is int and bottom <= z <= top
             for f in (ref,candidate) for r in f.pixels for z in r), "sample_out_of_range")
    return top-bottom


def score(n, sse, peak):
    m = {"n": n, "sse": sse}
    if not n:
        return {**m, "state":"unmeasured", "mse":None, "ratio":None, "db":None}
    if not sse:
        return {**m, "state":"infinite", "mse":"0", "ratio":"infinite", "db":None}
    ratio = Fraction(peak*peak*n,sse)
    return {**m, "state":"finite", "mse":str(Fraction(sse,n)), "ratio":str(ratio),
            "db":f"{10*log10(float(ratio)):.6f}"}


def sse_on(p, q, indexes):
    return sum((p[i]-q[i])**2 for i in indexes)


def picture(ref, other):
    peak = validate(ref,other)
    a = sum(ref.pixels,())
    b = sum(other.pixels,())
    rim = tuple(y*8+x for y in range(4) for x in EDGE)
    field = tuple(y*8+x for y in range(4) for x in FLAT)
    all_energy = sse_on(a,b,range(32))
    edge_energy = sse_on(a,b,rim)
    field_energy = sse_on(a,b,field)
    need(all_energy == edge_energy + field_energy,"partition_internal")
    d = [Fraction(sum(r[x] for r in other.pixels),4) for x in EDGE]
    r = [Fraction(sum(r[x] for r in ref.pixels),4) for x in EDGE]
    jump = d[1]-d[0]
    # Lab-only local gate, not a human perception model or a codec classifier.
    gate = edge_energy <= 25*len(rim) and abs(jump - (r[1]-r[0])) <= 12
    return {
        "all":score(32,all_energy,peak), "edge":score(8,edge_energy,peak),
        "flat":score(24,field_energy,peak), "roi_columns":list(EDGE),
        "jump":int(jump) if jump.denominator == 1 else str(jump),
        "dark_delta":int(d[0]-r[0]) if (d[0]-r[0]).denominator == 1 else str(d[0]-r[0]),
        "light_delta":int(d[1]-r[1]) if (d[1]-r[1]).denominator == 1 else str(d[1]-r[1]),
        "gate":"pass" if gate else "fail",
    }


def delta(audio, visual):
    return None if audio is None or visual is None else [audio[0]-visual[1],audio[1]-visual[0]]


def compare(ref,candidate,audio,visual):
    p = picture(ref,candidate)
    e = delta(audio,visual)
    if e is None:
        gate = "unmeasured"
    elif -10 <= e[0] <= e[1] <= 10:
        gate = "pass"
    elif e[0] > 10 or e[1] < -10:
        gate = "fail"
    else:
        gate = "mixed"
    return {"pair":ref.id, "generation":ref.generation, "audio_ms":audio, "visual_ms":visual,
            "psnr":p["all"]["ratio"], "sync_ms":e, "gate":gate}


def aggregate():
    # MSEs 1 and 16, with both equal-frame and other explicit weights.
    equal = Fraction(1+16,2)
    small_vs_big = Fraction(4*1+1*16,5)
    return {
        "component_plane_count_mean":str(equal), "component_sample_pool":str(small_vs_big),
        "frame_db_geometric_mse":str(4), "frame_equal_pixel_pool":str(equal),
        "frame_ratio":str(Fraction(255**2)/equal), "time_weighted_mse":str(small_vs_big),
        "time_weighted_reverse":str(Fraction(1+4*16,5)),
        "peak_wrong_gain_factor":str(Fraction(255**2,219**2)),
    }


def grid_oracle():
    choices = list(product(range(3),repeat=4))
    checks = 0
    counts = (0,1,4)
    for a,b in product(choices,repeat=2):
        for indexes in (range(4),(1,2),(0,3)):
            pairs = [(a[i],b[i]) for i in indexes]
            expect = sum(counts[abs(x-y)] for x,y in pairs)
            # The exact level-count reference has no energy/statistic helper.
            got = sse_on(a,b,indexes)
            need(got == expect == sse_on(b,a,indexes),"grid_energy")
            m = score(len(indexes),got,2)
            if a == b or not expect:
                need(m["state"] == "infinite" and m["mse"] == "0","grid_zero")
            else:
                need(m["state"] == "finite" and Fraction(m["ratio"])*expect == 4*len(indexes)
                     and Fraction(m["mse"])*len(indexes) == expect,"grid_ratio")
        checks += 1
    return checks


def evidence():
    # B and A are different synthetic events; B is an intentional pairing bait.
    b = replace(REF,pixels=columns(PATTERNS["shift"]),id="B")
    return {
        "space":{k:picture(REF,replace(REF,pixels=columns(c))) for k,c in PATTERNS.items()},
        "empty":score(0,0,255), "grid_pairs":grid_oracle(), "aggregate":aggregate(),
        "sync":{
            "late_exact":compare(REF,REF,(40,40),(79,81)),
            "good_halo":compare(REF,replace(REF,pixels=columns(PATTERNS["halo"])),(40,40),(39,41)),
            "missing_anchor":compare(REF,REF,(40,40),None),
            "nearest_bait_ms":delta((40,40),(39,41)),
            "nearest_pixels_sse":sse_on(sum(REF.pixels,()),sum(b.pixels,()),range(32)),
        },
    }


REJECTIONS = {
    "wrong-shape": (241,"shape_mismatch"),
    "shifted-crop": (242,"geometry_mismatch"),
    "wrong-component": (243,"component_mismatch"),
    "wrong-peak": (244,"range_contract_mismatch"),
    "nearest-frame": (245,"identity_mismatch"),
    "wrong-generation": (246,"generation_mismatch"),
    "zero-count-perfect": (247,"measurement_state_mismatch"),
    "posthoc-roi": (248,"region_contract_mismatch"),
    "global-replaces-edge": (249,"edge_gate_mismatch"),
    "mse-db-order": (250,"aggregate_order_mismatch"),
    "subsample-count": (251,"component_weight_mismatch"),
    "fill-sync-zero": (252,"sync_state_mismatch"),
    "padded-stride": (253,"shape_mismatch"),
    "clipped-sample": (254,"sample_out_of_range"),
}


def reject(name):
    variants = {
        "wrong-shape": lambda: replace(REF,pixels=REF.pixels[:3]),
        "shifted-crop": lambda: replace(REF,origin=(1,0)),
        "wrong-component": lambda: replace(REF,component="Cb-code"),
        "wrong-peak": lambda: replace(REF,code_range=(16,235)),
        "nearest-frame": lambda: replace(REF,id="B",pixels=columns(PATTERNS["shift"])),
        "wrong-generation": lambda: replace(REF,generation=8),
        "padded-stride": lambda: replace(REF,pixels=tuple(r+(0,) for r in REF.pixels)),
        "clipped-sample": lambda: replace(REF,pixels=columns(((4,32),))),
    }
    if name in variants:
        picture(REF,variants[name]())
        return
    if name == "zero-count-perfect":
        need(score(0,0,255)["state"] == "infinite","measurement_state_mismatch")
    elif name == "posthoc-roi":
        candidate = replace(REF,pixels=columns(PATTERNS["halo"]))
        got = picture(REF,candidate)
        edited_band = (0,1)
        n = 4*len(edited_band)
        old = tuple(y*8+x for y in range(4) for x in edited_band)
        fake = score(n,sse_on(sum(REF.pixels,()),sum(candidate.pixels,()),old),255)
        need(fake["sse"] == 0 and got["edge"]["sse"] > 0,"counterexample_internal")
        need(list(edited_band) == got["roi_columns"],"region_contract_mismatch")
    elif name == "global-replaces-edge":
        m = picture(REF,replace(REF,pixels=columns(PATTERNS["halo"])))
        global_gate = "pass" if Fraction(m["all"]["mse"]) <= 25 else "fail"
        need(global_gate == m["gate"],"edge_gate_mismatch")
    elif name == "mse-db-order":
        a = aggregate()
        need(a["frame_db_geometric_mse"] == a["frame_equal_pixel_pool"],"aggregate_order_mismatch")
    elif name == "subsample-count":
        a = aggregate()
        need(a["component_plane_count_mean"] == a["component_sample_pool"],"component_weight_mismatch")
    else:
        result = compare(REF,REF,(40,40),None)
        need(result["sync_ms"] == [0,0],"sync_state_mismatch")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--evidence",action="store_true")
    g.add_argument("--reject",choices=REJECTIONS)
    args = p.parse_args()
    try:
        if args.evidence:
            print(json.dumps(evidence(),sort_keys=True,separators=(",",":")))
            return 0
        reject(args.reject)
    except Invalid as exc:
        if args.reject:
            code, why = REJECTIONS[args.reject]
            if str(exc) == why:
                print(f"{args.reject}: {exc}",file=sys.stderr)
                return code
        print(f"UNVERIFIED: {exc}",file=sys.stderr)
        return 70
    print("UNVERIFIED: bad claim was not rejected",file=sys.stderr)
    return 70


if __name__ == "__main__":
    sys.exit(main())
