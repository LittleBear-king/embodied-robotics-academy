from dataclasses import dataclass, replace
import unittest


@dataclass(frozen=True)
class Spec:
    lo: int = 64
    hi: int = 128
    initial: int = 124
    alignment: int = 8
    source: int = 5
    vectors: tuple = ((5,"sample"),)
    automatic: int | None = 24
    prologue: int | None = 8
    local: int | None = 12
    scope: str = "toy-v1"
    nested: bool = False


def walk(s):
    if s.scope!="toy-v1" or s.nested:
        return "outside-model",()
    if len(dict(s.vectors))!=len(s.vectors) or dict(s.vectors).get(s.source)!="sample":
        return "vector-unverified",()
    sizes=(s.automatic,s.prologue,s.local)
    if any(x is None for x in sizes):
        return "unknown-frame",()
    if (not 0<=s.lo<=s.initial<=s.hi or s.alignment<=0 or s.initial%4
            or any(type(x) is not int or x<0 or x%4 for x in sizes)
            or s.alignment%4):
        raise ValueError("invalid stack geometry")
    auto,pro,local=sizes
    pad=(s.initial-auto)%s.alignment
    stages=(("alignment",pad),("automatic",auto),("prologue",pro),("local",local))
    cursor=s.initial
    trace=[]
    for label,size in stages:
        end=cursor-size
        if end<s.lo:
            return "below-bound",tuple(trace)
        trace.append((label,cursor,end))
        cursor=end
    for label,old,new in reversed(trace[:]):
        if cursor!=new:
            raise AssertionError("invalid inverse")
        trace.append(("restore-"+label,new,old))
        cursor=old
    return "returned",tuple(trace)


GOLD=(("alignment",124,120),("automatic",120,96),("prologue",96,88),
      ("local",88,76),("restore-local",76,88),("restore-prologue",88,96),
      ("restore-automatic",96,120),("restore-alignment",120,124))


class Tests(unittest.TestCase):
    def test_golden_and_equal(self):
        self.assertEqual(walk(Spec()),("returned",GOLD))
        self.assertEqual(walk(replace(Spec(),lo=76)),("returned",GOLD))
        self.assertEqual(walk(replace(Spec(),initial=120))[1][0],("alignment",120,120))

    def test_blocks(self):
        for changed,label in ((replace(Spec(),lo=77),"below-bound"),
                              (replace(Spec(),source=6),"vector-unverified"),
                              (replace(Spec(),local=None),"unknown-frame"),
                              (replace(Spec(),nested=True),"outside-model")):
            self.assertEqual(walk(changed)[0],label)
        self.assertEqual(len(walk(replace(Spec(),lo=77))[1]),3)
        with self.assertRaises(ValueError):
            walk(replace(Spec(),automatic=23))


if __name__=="__main__":
    unittest.main(verbosity=2)
