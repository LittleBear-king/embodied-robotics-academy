"""Position-only pedagogical ATE/increment errors; no SE(3) or device."""
from cmath import phase
from math import isfinite, pi, sqrt
import sys
import unittest


REF = (0j, 1+0j, 2+1j, 3+1j, 4+0j)
GLOBAL = tuple(1j*z+3-4j for z in REF)
SCALE = tuple(1.25*z for z in REF)
DRIFT = tuple(z+1j*v for z,v in zip(REF,(0,.10,-.05,.20,.55)))


def pairs(reference, estimate, offset=0):
    a, b = {}, {}
    for table, source, shift in ((a, reference, 0), (b,estimate,offset)):
        for stamp, point in source:
            key = stamp+shift
            if key in table or not all(isfinite(v) for v in (key,point.real,point.imag)):
                raise ValueError("invalid or duplicate synthetic sample")
            table[key] = point
    times = tuple(sorted(a.keys() & b.keys()))
    if len(times) < 2:
        raise ValueError("insufficient associations")
    return times, tuple(a[t] for t in times), tuple(b[t] for t in times)


def align(ref, est, mode):
    if len(ref) != len(est) or len(ref) < 2:
        raise ValueError("unpaired coordinates")
    if mode == "none":
        return tuple(est), 1.0, 0.0
    if mode not in {"rigid","similarity"}:
        raise ValueError("unknown alignment freedom")
    cr, ce = sum(ref)/len(ref), sum(est)/len(est)
    cross = sum((q-cr)*(p-ce).conjugate() for q,p in zip(ref,est))
    energy = sum(abs(p-ce)**2 for p in est)
    if abs(cross) <= 1e-15 or energy <= 1e-15:
        raise ValueError("alignment not observable")
    rotation = cross/abs(cross)
    scale = abs(cross)/energy if mode == "similarity" else 1.0
    return tuple(cr+scale*rotation*(p-ce) for p in est), scale, phase(rotation)


def rms(values):
    seq = tuple(values)
    return sqrt(sum(abs(v)**2 for v in seq)/len(seq))


def report(ref_samples, est_samples, mode, offset=0, delta=1):
    if delta <= 0:
        raise ValueError("increment needs positive exact time lag")
    times, ref, est = pairs(ref_samples, est_samples, offset)
    predicted, scale, rotation = align(ref, est, mode)
    errors = dict(zip(times, (p-q for p,q in zip(predicted,ref))))
    change = tuple(errors[t+delta]-errors[t] for t in times if t+delta in errors)
    return {"matched":len(times), "lag_pairs":len(change), "scale":scale, "rotation":rotation,
            "ate_translation_rmse":rms(errors.values()),
            "increment_rmse":rms(change) if change else None,
            "increment_norms":tuple(abs(z) for z in change)}


class Test(unittest.TestCase):
    def test_rigid_transform_oracle(self):
        r = report(enumerate(REF),enumerate(GLOBAL),"rigid")
        self.assertAlmostEqual(r["rotation"],-pi/2)
        self.assertEqual(r["scale"],1)
        self.assertAlmostEqual(r["ate_translation_rmse"],0)
        self.assertAlmostEqual(r["increment_rmse"],0)
        self.assertGreater(report(enumerate(REF),enumerate(GLOBAL),"none")["ate_translation_rmse"],1)

    def test_scale_ratio_cannot_be_hidden_without_declaration(self):
        r = report(enumerate(REF),enumerate(SCALE),"rigid")
        self.assertAlmostEqual(r["increment_norms"][0],.25)
        self.assertAlmostEqual(r["increment_rmse"],.25*sqrt(1.5))
        self.assertGreater(r["ate_translation_rmse"],0)
        s = report(enumerate(REF),enumerate(SCALE),"similarity")
        self.assertAlmostEqual(s["scale"],.8)
        self.assertAlmostEqual(s["ate_translation_rmse"],0)

    def test_local_drift_oracle(self):
        r = report(enumerate(REF),enumerate(DRIFT),"none")
        for read, expected in zip(r["increment_norms"],(.1,.15,.25,.35)):
            self.assertAlmostEqual(read,expected)
        self.assertGreater(report(enumerate(REF),enumerate(DRIFT),"similarity")["ate_translation_rmse"],0.10)

    def test_exact_time_policy_offset_and_no_silent_lag_pair(self):
        corrected = report(enumerate(REF),enumerate(REF,start=10),"none",offset=-10)
        self.assertEqual((corrected["matched"],corrected["lag_pairs"]),(5,4))
        with self.assertRaises(ValueError):
            report(enumerate(REF),enumerate(REF,start=10),"none")
        r = report(((0,0j),(3,1j)),((0,0j),(3,1j)),"none")
        self.assertEqual((r["lag_pairs"],r["increment_rmse"]),(0,None))
        with self.assertRaises(ValueError):
            align((1j,1j),(1j,1j),"rigid")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        for name, est in (("global",GLOBAL),("scale",SCALE),("drift",DRIFT)):
            for mode in ("none","rigid","similarity"):
                r = report(enumerate(REF),enumerate(est),mode)
                print(name,mode,r["matched"],r["lag_pairs"],*(round(r[k],6) for k in
                      ("scale","rotation","ate_translation_rmse","increment_rmse")))
    else:
        raise SystemExit("usage: trajectory_metrics.py [--test]")
