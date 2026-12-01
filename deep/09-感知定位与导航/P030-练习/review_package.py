"""Offline calibration review milestone. Synthetic affine proxy, not a camera model."""
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from math import sqrt
import argparse
import json
import unittest

VERSION = "review-demo-1"
POLICY_REV = "policy-1"
MAX_TRAIN = 0.1
MAX_HOLD = 0.5
FIT_POINTS = ((-4, -3), (-4, 3), (4, -3), (4, 3), (0, 0), (0, 2))
CHECK_POINTS = ((-2, -3), (2, 3), (3, -2), (-3, 2))


def digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(raw.encode("utf-8")).hexdigest()


def fit_predictor(rows):
    """Fit two outputs of [1,x,y] with exact normal equations for this small fixture."""
    z = [[Fraction(1), Fraction(x), Fraction(y)] for _, x, y, _, _ in rows]
    yy = [[Fraction(u), Fraction(v)] for _, _, _, u, v in rows]
    aug = [[sum(a[j]*a[k] for a in z) for k in range(3)] +
           [sum(a[j]*b[k] for a, b in zip(z, yy)) for k in range(2)] for j in range(3)]
    for k in range(3):
        pivot = next((i for i in range(k, 3) if aug[i][k]), None)
        if pivot is None:
            return None
        aug[k], aug[pivot] = aug[pivot], aug[k]
        d = aug[k][k]
        aug[k] = [a/d for a in aug[k]]
        for i in range(3):
            if i != k:
                d = aug[i][k]
                aug[i] = [a-d*b for a, b in zip(aug[i], aug[k])]
    return [r[3:] for r in aug]


def score(theta, rows):
    norms_sq = []
    for _, x, y, u, v in rows:
        e = [sum(k*t[j] for k, t in zip((1,x,y),theta))-q
             for j,q in enumerate((u,v))]
        norms_sq.append(sum(ej*ej for ej in e))
    return {"n": len(rows), "rms_virtual_pixels": sqrt(float(sum(norms_sq)/len(rows))),
            "max_virtual_pixels": sqrt(float(max(norms_sq)))}


def target(x, y):
    return 3+2*x-y, -2+x+3*y


def dataset(points, prefix, u_shift=0):
    return [[f"{prefix}-{i}", x, y, target(x,y)[0]+u_shift, target(x,y)[1]]
            for i, (x,y) in enumerate(points)]


def fixture(case):
    scope = {"fixture": "virtual-camera-A", "lens": "virtual-lens-4", "build": "b41",
             "clock_epoch": "epoch-2", "mirror": False}
    fit = dataset(FIT_POINTS, "fit", 2 if case=="bias" else 0)
    hold = dataset(CHECK_POINTS, "hold")
    if case=="line":
        fit = dataset([(i,2*i) for i in range(-3,3)], "fit")
    if case=="weak":
        fit = dataset([(-8,0),(-4,0),(3,0),(8,0),(0,1)], "fit")
    if case=="leak":
        hold[0] = fit[0][:]
    data = {"train": {"session_id": "fit-session-A","scope": scope.copy(),"rows": fit},
            "holdout": {"session_id": "hold-session-B","scope": scope.copy(),"rows": hold}}
    if case=="scope":
        data["holdout"]["scope"]["lens"] = "virtual-lens-5"
    manifest = {"schema_version": VERSION,"policy": POLICY_REV,"scope": scope.copy(),
                "digests": {key: digest(value) for key,value in data.items()}}
    if case=="tamper":
        data["train"]["rows"][0][3] += 1
    if case=="missing":
        data["holdout"]["rows"] = []
        manifest["digests"]["holdout"] = digest(data["holdout"])
    return manifest, data


def vertical_support(rows):
    # This is a fixture design gate, not a general observability measure.
    return min(sum(r[2]<0 for r in rows), sum(r[2]>0 for r in rows))


def report(manifest, data, consumer_scope):
    out = {"schema_version": VERSION,"policy": POLICY_REV,"manifest_sha256": digest(manifest),
           "model": "2D affine proxy, synthetic", "state": "PENDING", "reasons": [],
           "train_metrics": None, "holdout_metrics": None, "theta_exact": None,
           "unmeasured": ["physical intrinsics", "clock offset/drift", "hand-eye axes",
                          "lens distortion", "physical IMU", "device authorization"]}
    if manifest["schema_version"] != VERSION or manifest["policy"] != POLICY_REV:
        out["reasons"].append("version_unknown")
    if not (manifest["scope"] == consumer_scope == data["train"]["scope"] ==
            data["holdout"]["scope"]):
        out["reasons"].append("scope_mismatch")
    if any(digest(v) != manifest["digests"].get(k) for k,v in data.items()):
        out["reasons"].append("digest_mismatch")
    if out["reasons"]:
        out["state"]="BLOCK_METADATA"
        return out
    a,b=data["train"],data["holdout"]
    if (not a["rows"] or not b["rows"] or a["session_id"]==b["session_id"] or
        {r[0] for r in a["rows"]} & {r[0] for r in b["rows"]}):
        out.update(state="BLOCK_EVIDENCE",reasons=["missing_or_nonindependent_split"])
        return out
    theta=fit_predictor(a["rows"])
    if theta is None:
        out.update(state="BLOCK_EXCITATION",reasons=["rank_deficient"])
        return out
    if min(vertical_support(a["rows"]), vertical_support(b["rows"])) < 2:
        out.update(state="BLOCK_EXCITATION",reasons=["vertical_fixture_coverage"])
        return out
    out["theta_exact"]=[[str(v) for v in row] for row in theta]
    out["train_metrics"]=score(theta,a["rows"])
    out["holdout_metrics"]=score(theta,b["rows"])
    if out["train_metrics"]["max_virtual_pixels"] > MAX_TRAIN:
        out["reasons"].append("train_threshold")
    if out["holdout_metrics"]["max_virtual_pixels"] > MAX_HOLD:
        out["reasons"].append("holdout_threshold")
    out["state"]="REJECT_METRICS" if out["reasons"] else "PASS_FIXTURE_ONLY"
    return out


CASES=("clean","bias","line","weak","scope","tamper","leak","missing")


def run_case(case):
    m,d=fixture(case)
    return report(m,d,deepcopy(m["scope"]))


class Check(unittest.TestCase):
    def test_clean_hand_solution(self):
        r=run_case("clean")
        self.assertEqual(r["theta_exact"],[["3","-2"],["2","1"],["-1","3"]])
        self.assertEqual(r["state"],"PASS_FIXTURE_ONLY")
        self.assertEqual(r["holdout_metrics"]["max_virtual_pixels"],0)
        self.assertIn("physical intrinsics",r["unmeasured"])

    def test_holdout_is_not_fit(self):
        r=run_case("bias")
        self.assertEqual(r["theta_exact"][0],["5","-2"])
        self.assertEqual(r["train_metrics"]["max_virtual_pixels"],0)
        self.assertEqual(r["holdout_metrics"]["max_virtual_pixels"],2)
        self.assertEqual(r["reasons"],["holdout_threshold"])

    def test_rank_and_coverage_are_separate(self):
        self.assertEqual(run_case("line")["reasons"],["rank_deficient"])
        self.assertEqual(run_case("weak")["reasons"],["vertical_fixture_coverage"])
        self.assertIsNotNone(fit_predictor(fixture("weak")[1]["train"]["rows"]))

    def test_metadata_precedes_metrics(self):
        for case,why in (("scope","scope_mismatch"),("tamper","digest_mismatch")):
            r=run_case(case)
            self.assertEqual((r["state"],r["reasons"]),("BLOCK_METADATA",[why]))
            self.assertIsNone(r["theta_exact"])

    def test_heldout_binding(self):
        for name in ("leak","missing"):
            self.assertEqual(run_case(name)["state"],"BLOCK_EVIDENCE")

    def test_consumer_context_separate_and_unknown_policy(self):
        m,d=fixture("clean")
        self.assertEqual(report(m,d,m["scope"]|{"clock_epoch":"epoch-3"})["reasons"],
                         ["scope_mismatch"])
        m["policy"]="unsupported"
        self.assertEqual(report(m,d,m["scope"])["reasons"],["version_unknown"])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test",action="store_true")
    parser.add_argument("--bundle",choices=CASES)
    args=parser.parse_args()
    if args.test:
        unittest.main(argv=["review_package.py"],verbosity=2)
    elif args.bundle:
        m,d=fixture(args.bundle)
        print(json.dumps({"manifest":m,"inputs":d,"report":report(m,d,deepcopy(m["scope"]))},
                         ensure_ascii=False,sort_keys=True,indent=2))
    else:
        for n in CASES:
            r=run_case(n)
            print(n, r["state"], r["reasons"])
