from itertools import product
import unittest
from model import digest_check,fixture,overall,report

class Tests(unittest.TestCase):
    def test_independent_truth_completions(self):
        choices = {"pass":(True,), "fail":(False,), "unknown":(False,True)}
        for states in product(choices,repeat=3):
            verdicts = {all(completion) for completion in product(*(choices[s] for s in states))}
            answer = {(False,):"paper_fail",(True,):"paper_pass",(False,True):"paper_pending"}
            self.assertEqual(overall(states),answer[tuple(sorted(verdicts))],states)

    def test_paper_seven_and_mutation(self):
        d = fixture()
        rows = report(d)
        self.assertEqual(rows["counts"],{"paper_pass":1,"paper_pending":2,"paper_fail":4})
        self.assertEqual([c["decision"] for c in rows["cases"]],
                     ["paper_pass","paper_pending","paper_fail","paper_pending","paper_fail","paper_fail","paper_fail"])
        for row in rows["cases"]:
            self.assertEqual(row["real_release"],"not_authorized_by_classroom")
        self.assertEqual(rows["cases"][2]["gates"]["calibration"],("fail","calibration_binding_mismatch"))
        self.assertEqual(rows["cases"][5]["gates"]["calibration"],("fail","paper_residual_exceeds_limit"))
        self.assertEqual(rows["cases"][4]["gates"]["fault"][0],"unknown")
        d["cases"][4][2][3] = "paper-e"
        self.assertEqual(report(d)["cases"][4]["decision"],"paper_pending")
        d["cases"][0][3][3][0] += 1
        self.assertEqual(report(d)["cases"][0]["decision"],"paper_fail")

    def test_pin_and_invalid_identity(self):
        with self.assertRaisesRegex(ValueError,"digest"):
            digest_check(b"altered", "0"*64)
        d=fixture()
        d["cases"].append(d["cases"][0])
        with self.assertRaisesRegex(ValueError,"identity"):
            report(d)
