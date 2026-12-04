from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import unittest
from model import review

D=json.loads(Path(__file__).with_name("cases.json").read_text())
IDS=D["scope"]


class GuardReview(unittest.TestCase):
    def test_positive(self):
        d=deepcopy(D)
        self.assertEqual(review(**d),("paper-scope-passed",{k:("match","match") for k in IDS},"restored"))
        self.assertEqual(d,D)

    def test_effect_after_denial_and_overblocking(self):
        d=deepcopy(D);d["candidate"]["responses"][IDS[1]]=["deny","set"]
        self.assertEqual(review(**d)[1][IDS[1]][1],"effect-on-deny")
        d["candidate"]["responses"][IDS[0]]=["deny","none"]
        self.assertEqual(review(**d)[1][IDS[0]][1],"decision-drift")
        self.assertEqual(review(**d)[0],"blocked")

    def test_gates_and_recovery(self):
        d=deepcopy(D);d["candidate"]["scope"].append("额外")
        self.assertEqual(review(**d),("candidate-scope",None,"restored"))
        d=deepcopy(D);d["candidate"]["responses"].pop(IDS[1]);d["recovery"]["confirmed"]=False
        ans,_,rest=review(**d)
        self.assertEqual((ans,rest),("candidate-unproved","unverified"))
        d=deepcopy(D);d["recovery"]["allow_rows"]=[IDS[0]]
        self.assertEqual(review(**d)[2],"different")

    def test_baseline_and_identity(self):
        d=deepcopy(D);d["baseline"]["responses"].pop(IDS[0])
        self.assertEqual(review(**d)[0],"baseline-unproved")
        d=deepcopy(D);d["candidate"]["environment"][1]="其他"
        self.assertEqual(review(**d)[0],"candidate-identity")
        d=deepcopy(D);d["candidate"]["covered"]=None
        self.assertEqual(review(**d)[0],"candidate-coverage")

    def test_independent_admitted_sets(self):
        # encode each observed row as independent zero/one decision and effect bits.
        code=[None,[0,0],[0,1],[1,0],[1,1]]
        expected={"baseline":(4,4,1),"candidate":(4,1,1)}
        count=0
        for choices in product(range(5),repeat=6):
            d=deepcopy(D)
            for j,side in enumerate(expected):
                for i,id_ in enumerate(IDS):
                    b=code[choices[j*3+i]]
                    d[side]["responses"][id_]=None if b is None else [
                        ("deny","allow")[b[0]],("none",d["expected_effect"][id_])[b[1]]]
            old_good=choices[:3]==expected["baseline"]
            candidate_wrong=any(n not in (0,k) for n,k in zip(choices[3:],expected["candidate"]))
            expected_status=("baseline-unproved" if not old_good else
                             "blocked" if candidate_wrong else
                             "candidate-unproved" if 0 in choices[3:] else "paper-scope-passed")
            self.assertEqual(review(**d)[0],expected_status)
            count+=1
        self.assertEqual(count,15625)

    def test_invalid_rows_and_no_new_authority(self):
        d=deepcopy(D);d["roles"][IDS[2]]["after"]=True
        with self.assertRaises(ValueError):
            review(**d)
        d=deepcopy(D);d["candidate"]["responses"][IDS[0]]=["allow",False]
        with self.assertRaises(ValueError):
            review(**d)


if __name__=="__main__":
    unittest.main()
