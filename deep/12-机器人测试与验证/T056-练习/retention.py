"""Pure synthetic ledger; no memory pressure, system sampling, or actual workload."""
from dataclasses import dataclass, replace
import sys
import unittest


@dataclass(frozen=True)
class Row:
    tick: int
    phase: str
    retained: int | None
    resident_proxy: int


def make(case):
    if case not in ("warmup","retained growth","release lag"):
        raise ValueError("unknown synthetic case")
    values={
        "warmup":(2,4,6,6,6,6,2,2,2),
        "retained growth":(2,4,6,8,10,12,12,12,12),
        "release lag":(2,4,6,6,6,6,2,2,2),
    }[case]
    proxies={
        "warmup":(4,6,8,8,8,8,5,4,4),
        "retained growth":(4,6,8,10,12,14,14,14,14),
        "release lag":(4,6,8,8,8,8,8,5,4),
    }[case]
    return tuple(Row(i,"work" if i<6 else "drain",x,proxies[i]) for i,x in enumerate(values))


def audit(rows):
    if len(rows)!=9 or [r.tick for r in rows]!=list(range(9)) or [
        r.phase for r in rows]!=["work"]*6+["drain"]*3:
        raise ValueError("need fixed two-phase synthetic trace")
    if any(r.retained is None for r in rows):
        return {"kind":"unknown logical evidence"}
    if any(type(v) is not int or v<0 for r in rows for v in (r.retained,r.resident_proxy)):
        raise ValueError("bad unit count")
    core=[r.retained for r in rows]
    resident=[r.resident_proxy for r in rows]
    steps=[b-a for a,b in zip(core[:5],core[1:6])]
    plateau=len(set(core[2:6]))==1
    conserved_at_end=core[-1]==core[0]
    delayed=core[6]==core[0] and resident[6]==resident[5] and resident[-1]<resident[6]
    growth=all(d>0 for d in steps) and core[-1]>core[0]
    kind=("growth and residual; cause unproven" if growth
          else "release lag compatible" if plateau and delayed
          else "warmup plateau compatible" if plateau and conserved_at_end
          else "unclassified under fixture")
    return {"kind":kind,"after_drain_logical_delta":core[-1]-core[0],
            "after_drain_proxy_delta":resident[-1]-resident[0],
            "work_proxy_peak":max(resident[:6]),"first_prefix":tuple(core[:3])}


class Checks(unittest.TestCase):
    def test_initial_growth_same(self):
        self.assertEqual({audit(make(k))["first_prefix"] for k in
                          ("warmup","retained growth","release lag")},{(2,4,6)})
        self.assertEqual(audit(make("warmup"))["kind"],"warmup plateau compatible")

    def test_lag_not_retention(self):
        w,l=make("warmup"),make("release lag")
        self.assertEqual(tuple(r.retained for r in w),tuple(r.retained for r in l))
        self.assertNotEqual(w[6].resident_proxy,l[6].resident_proxy)
        self.assertEqual(audit(l)["kind"],"release lag compatible")
        self.assertEqual(audit(l)["after_drain_proxy_delta"],0)

    def test_persistent_residual_requires_investigation(self):
        r=audit(make("retained growth"))
        self.assertEqual((r["after_drain_logical_delta"],r["after_drain_proxy_delta"]),(10,10))
        self.assertIn("cause unproven",r["kind"])

    def test_same_endpoints_hide_different_phase(self):
        a,b=(audit(make(k)) for k in ("warmup","release lag"))
        for k in ("after_drain_logical_delta","after_drain_proxy_delta","work_proxy_peak"):
            self.assertEqual(a[k],b[k])
        self.assertNotEqual(a["kind"],b["kind"])

    def test_wrong_scalar_rejected(self):
        x=make("warmup")
        with self.assertRaises(ValueError): audit((replace(x[0],resident_proxy=-1),*x[1:]))

    def test_missing_and_phase(self):
        base=make("warmup")
        self.assertEqual(audit(base[:6]+(replace(base[6],retained=None),)+base[7:]),
                         {"kind":"unknown logical evidence"})
        with self.assertRaises(ValueError): audit(base[::-1])

if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for case in ("warmup","retained growth","release lag"):
            trace=make(case)
            print(case,[(r.retained,r.resident_proxy) for r in trace],audit(trace))
    else:
        sys.exit("use --test or no argument")
