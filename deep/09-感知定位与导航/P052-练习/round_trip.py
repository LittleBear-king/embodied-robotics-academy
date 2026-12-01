"""Deterministic one-axis patch matching, no camera or dependencies."""
import sys
import unittest

REF = (8,2,1,9,4,2,6,7,0,3,8,4,0,5,2,9,6,0,8,1,6,3,2,0,9,7,2,4,5,1)
POINTS = (7, 14, 21)
SHIFT = 2


def frames(case):
    dst = [3, 6] + list(REF[:-2])
    if case == "bright":
        dst = [v+8 for v in dst]
    elif case == "occluded":
        dst[14:19] = [2]*5
    elif case != "translated":
        raise ValueError(case)
    return REF, tuple(dst)


def patch(signal, center):
    if 2 <= center < len(signal)-2:
        return signal[center-2:center+3]
    return None


def cost(a,b,centered):
    # Integer arithmetic: centered residual scaled by patch size.
    difference = [x-y for x,y in zip(a,b,strict=True)]
    if centered:
        total, n = sum(difference), len(difference)
        difference = [n*v-total for v in difference]
    return sum(v*v for v in difference)


def match(a,b,p,centered):
    template = patch(a,p)
    if template is None:
        return None
    scores = [(cost(template,q,centered),i)
              for i in range(p-3,p+4)
              if (q := patch(b,i)) is not None]
    scores.sort()
    # No arbitrary tie-breaking, even if the sorting order is deterministic.
    if not scores or (len(scores)>1 and scores[0][0]==scores[1][0]):
        return None
    return scores[0][1]


def track(a,b,p,centered):
    q = match(a,b,p,centered)
    if q is None:
        return q, None, "no_forward"
    back = match(b,a,q,centered)
    if back is None:
        return q, back, "no_backward"
    return q, back, "accept" if back == p else "round_trip"


def run(case,centered):
    a,b = frames(case)
    rows = [(p,*track(a,b,p,centered)) for p in POINTS]
    error = [abs(q-(p+SHIFT)) for p,q,_,status in rows if status=="accept"]
    return rows, len(error), max(error,default=None)


class Tests(unittest.TestCase):
    def test_true_positions_independently(self):
        self.assertEqual(POINTS, (7,14,21))
        for p,q in ((7,9),(14,16),(21,23)):
            self.assertEqual(REF[p-2:p+3],frames("translated")[1][q-2:q+3])
        self.assertEqual(run("translated",False)[1:],(3,0))

    def test_brightness_cost(self):
        self.assertEqual(cost((1,2,3),(9,10,11),False),192)
        self.assertEqual(cost((1,2,3),(9,10,11),True),0)
        self.assertEqual(run("bright",True)[1:],(3,0))

    def test_occlusion_detected_in_target_fixture(self):
        rows,n,err = run("occluded",True)
        p,q,back,status = rows[1]
        self.assertEqual((p,q,back,status),(14,16,19,"round_trip"))
        self.assertEqual((n,err),(2,0))

    def test_missing_and_tied_are_not_zero(self):
        self.assertEqual(track(REF,REF,0,True),(None,None,"no_forward"))
        self.assertIsNone(match((2,)*10,(2,)*10,4,True))

    def test_consistency_is_not_ground_truth(self):
        repeated = (0,2,7,4)*8
        q,back,status = track(repeated,repeated,12,True)
        self.assertEqual((q,back,status),(12,12,"accept"))
        self.assertNotEqual(q,16)  # physical shift exactly one period

    def test_all_attempts_retained(self):
        for case in ("translated","bright","occluded"):
            for centered in (False,True):
                rows,n,err = run(case,centered)
                self.assertEqual(len(rows),3)
                self.assertEqual(n,sum(row[-1]=="accept" for row in rows))
                self.assertEqual(err is None,n==0)


if __name__ == "__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        for name in ("translated","bright","occluded"):
            for centered in (False,True):
                rows,n,err = run(name,centered)
                print(name,"centered" if centered else "raw",f"accepted={n}/3",
                      f"max_error_retained={err}",rows)
    else:
        raise SystemExit("usage: round_trip.py [--test]")
