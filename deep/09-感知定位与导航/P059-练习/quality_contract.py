"""Synthetic already-computed translation messages, no frontend, sensor or fusion."""
from dataclasses import dataclass, replace
import math
import sys
import unittest


@dataclass(frozen=True)
class Edge:
    name: str = "laser"
    source: str = "S1"
    target: str = "S0"
    start: int = 1
    end: int = 2
    tx: float = .2
    ty: float = -.1
    used: int = 8
    proposed: int = 10
    version: str = "virtual-v1"
    epoch: str = "map-1"
    unit: str = "abstract-length"
    covariance: tuple | None = (4.,1.,1.,3.)
    weak: str | None = None


def review(e):
    issues=[]
    if e.source == e.target or not e.source or not e.target or e.start>=e.end:
        issues.append("frame_or_interval")
    if not (math.isfinite(e.tx) and math.isfinite(e.ty)):
        issues.append("nonfinite_pose")
    if not (0 < e.used <= e.proposed):
        issues.append("counts")
    if not e.version or not e.epoch or e.unit!="abstract-length":
        issues.append("metadata")
    if e.covariance is None:
        if e.weak not in ("x","y","scale"):
            issues.append("unexplained_quality")
    else:
        if len(e.covariance)!=4:
            issues.append("invalid_covariance")
        else:
            a,b,c,d=e.covariance
            if not all(map(math.isfinite,(a,b,c,d))) or b!=c or a<=0 or d<=0 or a*d<=b*b:
                issues.append("invalid_covariance")
        if e.weak is not None:
            issues.append("ambiguous_encoding")
    if issues:
        return "reject",tuple(issues)
    if e.weak=="scale":
        return "nonmetric",("scale_unknown",)
    if e.weak is not None:
        return "partial",(f"{e.weak}_not_measured",)
    return "full",()


def cases():
    x=Edge()
    yield "clean",x
    yield "wall",replace(x,used=10,covariance=None,weak="x")
    yield "vision_scale",replace(x,name="vision",covariance=None,weak="scale")
    yield "percentage_only",replace(x,covariance=None)
    yield "bad_frame",replace(x,source="S0")
    yield "changed_epoch_not_checked_at_edge_level",replace(x,epoch="map-2")
    yield "bad_covariance",replace(x,covariance=(1.,2.,2.,1.))


def compose(first,second):
    """first maps middle->start frame; second maps end->middle frame."""
    if any(review(e)[0]!="full" for e in (first,second)):
        return None
    if first.source!=second.target or first.end!=second.start or first.epoch!=second.epoch:
        return None
    # Return translation only, never manufacture a covariance supporting it.
    return (first.tx+second.tx, first.ty+second.ty)


class Test(unittest.TestCase):
    def test_equal_inliers_different_semantics(self):
        x=Edge()
        self.assertEqual(review(x),("full",()))
        self.assertEqual(review(replace(x,covariance=None,weak="x")),("partial",("x_not_measured",)))
        self.assertEqual(review(replace(x,covariance=None,weak="scale")),("nonmetric",("scale_unknown",)))
        self.assertEqual(review(replace(x,covariance=None))[0],"reject")

    def test_number_and_matrix_validation(self):
        for c in ((1.,),(1.,2.,2.,1.),(1.,0.,1.,1.),(1.,1.,1.,1.),(math.inf,0.,0.,1.)):
            self.assertEqual(review(Edge(covariance=c)),("reject",("invalid_covariance",)))
        self.assertIn("counts",review(Edge(used=11))[1])
        self.assertIn("nonfinite_pose",review(Edge(tx=float("nan")))[1])

    def test_chaining_needs_namespace(self):
        a=Edge(tx=1,ty=2)
        b=Edge(source="S2",target="S1",start=2,end=3,tx=3,ty=-1)
        self.assertEqual(compose(a,b),(4,1))
        self.assertIsNone(compose(b,a))
        self.assertEqual(review(replace(b,epoch="map-2"))[0],"full")
        self.assertIsNone(compose(a,replace(b,epoch="map-2")))
        self.assertIsNone(compose(a,replace(b,start=1)))
        self.assertIsNone(compose(a,replace(b,covariance=None,weak="x")))

    def test_retains_multiple_rejections(self):
        self.assertEqual(review(Edge(start=2,used=0,version=""))[1],
                         ("frame_or_interval","counts","metadata"))

    def test_expected_cases(self):
        self.assertEqual([review(e)[0] for _,e in cases()],
                         ["full","partial","nonmetric","reject","reject","full","reject"])


if __name__ == "__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        for k,e in cases():
            print(k,*review(e),f"used/proposed={e.used}/{e.proposed}",e.version,e.epoch)
    else:
        raise SystemExit("usage: quality_contract.py [--test]")
