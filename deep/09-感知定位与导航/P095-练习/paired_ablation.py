"""Synthetic paired ablation with shared immutable stimuli; no real estimator."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from random import Random
import sys
import unittest


@dataclass(frozen=True)
class Stimulus:
    scene: str
    seed: int
    truth: tuple
    raw: tuple
    cue: tuple


@dataclass(frozen=True)
class Outcome:
    stimulus: Stimulus
    branch: str
    mae: Q | None
    state: str


def make(scene,seed):
    rng=Random(seed)
    truth=tuple(map(Q,range(4)))
    bias, correction={"bias":(Q(3,5),Q(1,2)), "misleading":(Q(0),Q(3,5)),
                       "neutral":(Q(0),Q(0)), "missing":(Q(3,5),Q(1,2))}[scene]
    raw=tuple(t+bias+Q(rng.randint(-2,2),100) for t in truth)
    if scene=="missing":
        raw=(raw[0],None,*raw[2:])
    return Stimulus(scene,seed,truth,raw,(correction,)*4)


def run(s,branch):
    if branch not in {"full","ablated"} or not s.truth or len(s.truth)!=len(s.raw) or len(s.raw)!=len(s.cue):
        raise ValueError("invalid frozen test input")
    if None in s.raw or (branch=="full" and None in s.cue):
        return Outcome(s,branch,None,"unknown")
    errors=tuple(abs(raw-q-(cue if branch=="full" else 0))
                 for q,raw,cue in zip(s.truth,s.raw,s.cue))
    return Outcome(s,branch,sum(errors)/len(errors),
                   "failure" if max(errors)>Q(1,2) else "ok")


def pair_report(full,ablated):
    by={}
    for pool,expected in ((full,"full"),(ablated,"ablated")):
        branch={}
        for out in pool:
            k=out.stimulus.scene,out.stimulus.seed
            if out.branch!=expected or k in branch:
                raise ValueError("mixed branch or duplicate identity")
            branch[k]=out
        by[expected]=branch
    if by["full"].keys()!=by["ablated"].keys():
        raise ValueError("unpaired roster")
    rows=[]
    for k in sorted(by["full"]):
        a,b=(by[label][k] for label in ("full","ablated"))
        if a.stimulus!=b.stimulus:
            raise ValueError("different raw stimuli")
        delta=a.mae-b.mae if a.mae is not None and b.mae is not None else None
        rows.append((k,delta,a.state,b.state))
    known=[row[1] for row in rows if row[1] is not None]
    return (tuple(rows),sum(known)/len(known) if known else None,len(known),
            tuple(row[0] for row in rows if row[2]=="failure"),
            tuple(row[0] for row in rows if row[3]=="failure"))


PACK=tuple(make(scene,seed) for scene in ("bias","misleading","neutral","missing") for seed in (7,19))


class Test(unittest.TestCase):
    def test_independent_no_noise_exact_error_and_flip(self):
        tr=(Q(0),Q(1))
        s=Stimulus("manual",0,tr,(Q(3,5),Q(8,5)),(Q(1,2),Q(1,2)))
        a,b=run(s,"full"),run(s,"ablated")
        self.assertEqual((a.mae,b.mae),(Q(1,10),Q(3,5)))
        self.assertEqual(pair_report((a,),(b,)),(
            ((("manual",0),Q(-1,2),"ok","failure"),),Q(-1,2),1,(),(("manual",0),)))

    def test_mean_never_erases_failed_or_unknown_scenes(self):
        r=pair_report((run(s,"full") for s in PACK),(run(s,"ablated") for s in PACK))
        self.assertEqual(r[2],6)
        self.assertEqual(r[3],(("misleading",7),("misleading",19)))
        self.assertEqual(r[4],(("bias",7),("bias",19)))
        self.assertEqual(tuple(row[0] for row in r[0] if row[1] is None),(("missing",7),("missing",19)))
        for _,d,_,_ in (row for row in r[0] if row[0][0]=="bias"):
            self.assertEqual(d,Q(-1,2))

    def test_unpaired_and_mutated_stimulus_rejected(self):
        s=PACK[0]
        a,b=run(s,"full"),run(s,"ablated")
        for aa,bb in (((a,a),(b,)),((a,),()),((a,),(run(replace(s,raw=(Q(0),)*4),"ablated"),))):
            with self.subTest(aa=aa,bb=bb),self.assertRaises(ValueError):
                pair_report(aa,bb)

    def test_empty_or_missing_is_not_zero_difference(self):
        self.assertEqual(pair_report((),())[1:3],(None,0))
        s=make("missing",7)
        self.assertEqual(pair_report((run(s,"full"),),(run(s,"ablated"),))[1:3],(None,0))
        self.assertEqual(make("bias",7),make("bias",7))
        self.assertNotEqual(make("bias",7),make("bias",19))


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        rows,mean,n,failed_full,failed_ablated=pair_report(
            (run(s,"full") for s in PACK),(run(s,"ablated") for s in PACK))
        for row in rows: print(row)
        print("mean delta, paired n, failed full, failed ablated",mean,n,failed_full,failed_ablated)
    else:
        raise SystemExit("usage: paired_ablation.py [--test]")
