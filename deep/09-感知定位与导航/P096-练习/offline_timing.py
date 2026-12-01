"""A toy stage event timeline, not a wall-clock benchmark."""
from dataclasses import dataclass, replace
import sys
import unittest


@dataclass(frozen=True)
class Row:
    capture: int
    estimate: tuple[int,int] | None
    mapping: tuple[int,int] | None
    logger: tuple[int,int] | None
    planning: tuple[int,int] | None
    mode: str


def simulate(mode, map_cost=3, captures=(0,4,8)):
    if mode not in ("off","async","sync") or map_cost<=0 or any(a>=b for a,b in zip(captures,captures[1:])):
        raise ValueError("invalid synthetic schedule")
    est_free=map_free=log_free=plan_free=0
    rows=[]
    for at in captures:
        e=max(est_free,at); est_free=e+2
        m=max(map_free,est_free); map_free=m+map_cost
        log=None
        if mode!="off":
            l=max(log_free,map_free); log_free=l+5
            log=(l,log_free)
        ready=log_free if mode=="sync" else map_free
        p=max(plan_free,ready); plan_free=p+2
        rows.append(Row(at,(e,est_free),(m,map_free),log,(p,plan_free),mode))
    return tuple(rows)


def review(r, budget=10):
    if r.mode not in ("off","async","sync") or budget<=0:
        raise ValueError("invalid timing contract")
    if r.mode=="off" and r.logger is not None:
        raise ValueError("logger recorded while disabled")
    if r.planning is None:
        return "unknown",None
    if not 0<=r.capture<=r.planning[0]<=r.planning[1]:
        raise ValueError("causal or monotonic clock violation")
    if None in (r.estimate,r.mapping) or (r.mode=="sync" and r.logger is None):
        return "unknown",{"end_to_end":r.planning[1]-r.capture}
    e0,e1=r.estimate; m0,m1=r.mapping; p0,p1=r.planning
    l0,l1=r.logger if r.logger is not None else (m1,m1)
    ready=l1 if r.mode=="sync" else m1
    if not (0<=r.capture<=e0<=e1<=m0<=m1<=l0<=l1 and ready<=p0<=p1):
        raise ValueError("causal or monotonic clock violation")
    elapsed=p1-r.capture
    return ("met" if elapsed<=budget else "missed",
            {"capture_to_estimate":e1-r.capture, "estimate_queue":e0-r.capture,
             "estimate_service":e1-e0,"map_queue":m0-e1,
             "map_service":m1-m0,"logger_queue":None if r.mode=="async" and r.logger is None else l0-m1,
             "logger_service":None if r.mode=="async" and r.logger is None else l1-l0,"logger_on_path":ready-m1,
             "plan_queue":p0-ready,"plan_service":p1-p0,"end_to_end":elapsed})


class Test(unittest.TestCase):
    def test_async_logger_not_added_to_critical_path(self):
        clean,async_rows=simulate("off"),simulate("async")
        self.assertEqual([r.planning for r in clean],[r.planning for r in async_rows])
        measures=[review(r)[1] for r in async_rows]
        self.assertEqual([m["end_to_end"] for m in measures],[7,7,7])
        self.assertEqual([m["logger_queue"] for m in measures],[0,1,2])
        self.assertTrue(all(m["logger_service"]==5 and m["logger_on_path"]==0 for m in measures))

    def test_sync_logging_deadline_and_exact_decomposition(self):
        for expected,row in zip((12,13,14),simulate("sync")):
            status,m=review(row)
            self.assertEqual(status,"missed")
            self.assertEqual(m["end_to_end"],expected)
            self.assertEqual(m["logger_on_path"],m["logger_queue"]+m["logger_service"])
            self.assertEqual(expected,sum(m[k] for k in
                ("capture_to_estimate","map_queue","map_service","logger_on_path","plan_queue","plan_service")))

    def test_map_bottleneck_shows_service_plus_backlog(self):
        rows=simulate("async",map_cost=7)
        self.assertEqual([review(r)[1]["map_queue"] for r in rows],[0,3,6])
        self.assertEqual([review(r)[1]["end_to_end"] for r in rows],[11,14,17])

    def test_unknown_timestamps_not_zero_and_causality_error(self):
        row=simulate("async")[0]
        self.assertEqual(review(replace(row,mapping=None)),("unknown",{"end_to_end":7}))
        status,m=review(replace(row,logger=None))
        self.assertEqual((status,m["logger_service"],m["end_to_end"]),("met",None,7))
        self.assertEqual(review(replace(row,planning=None)),("unknown",None))
        with self.assertRaises(ValueError):
            review(replace(row,planning=(1,2)))


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        for mode,cost in (("off",3),("async",3),("sync",3),("async",7)):
            for r in simulate(mode,cost): print(mode,cost,r,*review(r))
    else:
        raise SystemExit("usage: offline_timing.py [--test]")
