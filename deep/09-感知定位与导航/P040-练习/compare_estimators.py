"""Three synthetic estimators on one truth tape; counts are operations, not timings."""
from collections import Counter
from math import erfc, exp, sqrt
from random import Random
from statistics import fmean
import argparse
import unittest

GRID=tuple(range(-3,4))
COUNT=70
CASES={
    # (t, signed nominal movement, truth, observation kind, observation, R, arrival tag)
    "symmetry": [(1,0,3,"abs",3,.10,"valid"),(2,0,3,"signed",3,.25,"valid")],
    "bad-noise": [(1,0,0,"signed",0,.4,"valid"),(2,0,0,"signed",3,.14,"valid"),
                  (3,0,0,"signed",3,.14,"valid"),(4,0,0,"signed",3,.14,"valid")],
    "missing": [(1,0,0,"signed",0,.4,"valid"),(2,1,1,"signed",None,.4,"missing"),
                (3,1,2,"signed",0,.4,"stale"),(4,0,2,"signed",2,.4,"valid")],
}


def likelihood(x, z, r, kind):
    predicted=abs(x) if kind=="abs" else x
    return exp(-.5*(z-predicted)**2/r)


def weighted_scores(rows, truth):
    pos=Counter()
    for x,w in rows:
        pos[x]+=w
    max_mass=max(pos.values())
    candidates=[x for x,p in sorted(pos.items()) if abs(p-max_mass)<1e-12]
    chosen=candidates[0]
    mode_signs=tuple(k for k,w in (("negative",sum(p for x,p in pos.items() if x<0)),
                                   ("positive",sum(p for x,p in pos.items() if x>0))) if w>.25)
    return dict(point=chosen,abs_error=abs(chosen-truth),map_ties=tuple(candidates),
                signed_branches=mode_signs,truth_mass=pos[truth])


def gaussian_truth_bin(mu,var,truth):
    if not var:
        return float(truth-.5<=mu<truth+.5)
    d=sqrt(2*var)
    lo,hi=(truth-.5-mu)/d,(truth+.5-mu)/d
    if hi<0:
        lo,hi=-hi,-lo
    return .5*(erfc(lo)-erfc(hi))


def resample(rows, phase, work):
    n=len(rows)
    j=0
    cum=rows[0][1]
    out=[]
    for i in range(n):
        u=phase+i/n
        while u>=cum and j<n-1:
            j+=1
            cum+=rows[j][1]
            work["resample_cdf_advance"]+=1
        out.append((rows[j][0],1/n))
        work["resample_select"]+=1
    return out


def run(rows, method):
    if method not in {"grid","particle","ekf"}:
        raise ValueError("unknown method")
    exact=[(x,1/len(GRID)) for x in GRID]
    particles=[(x,1/COUNT) for x in GRID for _ in range(COUNT//len(GRID))]
    m,p=0.,4.   # moments of equal-mass GRID; not the same distribution
    rng=Random(40040)
    work=Counter()
    out=[]
    for t,u,truth,kind,value,r,tag in rows:
        if r<=0 or kind not in {"abs","signed"} or tag not in {"valid","missing","stale"}:
            raise ValueError("unsupported fixture contract")
        status=tag if tag!="valid" else "update"
        if method=="ekf":
            m+=u
            work["propagate_state"]+=1
            if tag=="valid":
                work["model_eval"]+=1
                if kind=="abs" and m==0:
                    status="model_nondifferentiable"
                else:
                    h=abs(m) if kind=="abs" else m
                    H=-1 if kind=="abs" and m<0 else 1
                    k=p*H/(p*H*H+r)
                    m+=k*(value-h)
                    p=(1-k*H)**2*p+k*k*r
                    work["scalar_correction"]+=1
            score=dict(point=m,abs_error=abs(m-truth),map_ties=None,signed_branches=None,
                       truth_mass=gaussian_truth_bin(m,p,truth),position_variance=p,
                       pre_resample_ess=None,positive_support=None)
        else:
            v=exact if method=="grid" else particles
            ess=None
            v=[(x+u,w) for x,w in v]
            work["propagate_state"]+=len(v)
            if tag=="valid":
                v=[(x,w*likelihood(x,value,r,kind)) for x,w in v]
                work["model_eval"]+=len(v)
                total=sum(w for x,w in v)
                if not total:
                    raise ValueError("fixture underflow: no probability update")
                v=[(x,w/total) for x,w in v]
                work["normalization_term"]+=len(v)
                if method=="particle":
                    ess=1/sum(w*w for _,w in v)
                    work["ess_term"]+=len(v)
                    if ess<len(v)/2:
                        # Symmetric fixture order deliberately retained; no truth used in filter.
                        v=resample(v,rng.random()/len(v),work)
            if method=="grid":
                exact=v
            else:
                particles=v
            score=weighted_scores(v,truth)
            score.update(position_variance=None,pre_resample_ess=ess,
                         positive_support=len({x for x,w in v if w>0}))
        out.append(dict(t=t,truth=truth,status=status,**score))
    return out,dict(work)


class Check(unittest.TestCase):
    def test_symmetry_two_modes_and_ekf_reason(self):
        for alg in ("grid","particle"):
            a,b=run(CASES["symmetry"],alg)[0]
            self.assertEqual(a["map_ties"],(-3,3) if alg=="grid" else (-3,))
            self.assertEqual(a["signed_branches"],("negative","positive"))
            self.assertGreater(a["truth_mass"],.47)
            self.assertEqual(a["abs_error"],6)
            self.assertEqual(b["abs_error"],0)
        self.assertEqual(run(CASES["symmetry"],"ekf")[0][0]["status"],"model_nondifferentiable")

    def test_mismatch_all_can_be_confidently_wrong(self):
        for alg in ("grid","particle","ekf"):
            out,_=run(CASES["bad-noise"],alg)
            self.assertGreaterEqual(out[-1]["abs_error"],1)
            self.assertLess(out[-1]["truth_mass"],.01)

    def test_missing_stale_are_not_zero(self):
        for alg in ("grid","particle","ekf"):
            rows,ops=run(CASES["missing"],alg)
            self.assertEqual([r["status"] for r in rows],["update","missing","stale","update"])
            for i in (1,2):
                self.assertAlmostEqual(rows[i]["point"]-rows[i-1]["point"],1)
            self.assertEqual(ops["model_eval"],2*({"grid":7,"particle":70,"ekf":1}[alg]))

    def test_truth_is_scoring_only(self):
        for alg in ("grid","particle","ekf"):
            old=run(CASES["missing"],alg)
            altered=[(t,u,v+8,k,z,r,tag) for t,u,v,k,z,r,tag in CASES["missing"]]
            new=run(altered,alg)
            self.assertEqual([r["point"] for r in old[0]],[r["point"] for r in new[0]])
            self.assertEqual(old[1],new[1])

    def test_common_tape_operation_scale(self):
        for alg,n in (("grid",7),("particle",70),("ekf",1)):
            out,ops=run(CASES["symmetry"],alg)
            self.assertEqual(ops["propagate_state"],2*n)
            self.assertEqual(ops["model_eval"],2*n)

    def test_repeated_replay(self):
        self.assertEqual(run(CASES["symmetry"],"particle"),run(CASES["symmetry"],"particle"))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--test",action="store_true")
    a=p.parse_args()
    if a.test:
        unittest.main(argv=["compare_estimators.py"],verbosity=2)
    else:
        for label,rows in CASES.items():
            for alg in ("grid","particle","ekf"):
                out,ops=run(rows,alg)
                print(label,alg,"MAE",round(fmean(r["abs_error"] for r in out),6),"ops",ops)
                for row in out:
                    print(" ",row)
