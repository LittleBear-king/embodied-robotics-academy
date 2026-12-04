from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Decision:
    state: str
    forward_ticks: int | None


def schedule(*, modulus, sampled, target, install, max_age, actual_age, window_proved=True):
    """Toy comparator applies a write strictly after sampling the install tick."""
    if (type(modulus) is not int or modulus < 4 or modulus % 2
            or any(type(x) is not int or not 0 <= x < modulus
                   for x in (sampled,target,install))
            or type(max_age) is not int or not 0 <= max_age < modulus//2
            or type(actual_age) is not int or actual_age < 0):
        raise ValueError("invalid tick or proof budget")
    if (not window_proved or actual_age > max_age
            or (install-sampled) % modulus != actual_age):
        return Decision("unknown",None)
    d=(target-sampled)%modulus
    if d==0:
        return Decision("equal-at-read",None)
    if d==modulus//2:
        return Decision("ambiguous",None)
    if d>modulus//2:
        return Decision("past-at-read",None)
    if d==actual_age:
        return Decision("equal-at-install",None)
    if d<actual_age:
        return Decision("passed-before-install",None)
    return Decision("armed",d-actual_age)


def replay_next(modulus, install_time, target):
    """Oracle: enumerate ticks strictly after install; equality is level per tick."""
    return next(t for t in range(install_time+1,install_time+modulus+1)
                if t%modulus==target)


class Tests(unittest.TestCase):
    def case(self,target,age,**kw):
        return schedule(modulus=16,sampled=14,target=target,
                        install=(14+age)%16,actual_age=age,max_age=3,**kw)

    def test_equal_and_passed(self):
        self.assertEqual(self.case(14,0).state,"equal-at-read")
        self.assertEqual(self.case(0,2).state,"equal-at-install")
        self.assertEqual(self.case(15,2).state,"passed-before-install")
        self.assertEqual(self.case(13,0).state,"past-at-read")
        self.assertEqual(replay_next(16,16,0),32)
        self.assertEqual(replay_next(16,16,15),31)

    def test_wrap_and_unknown(self):
        self.assertEqual(self.case(1,2),Decision("armed",1))
        self.assertEqual(self.case(6,0).state,"ambiguous")
        self.assertEqual(self.case(1,18).state,"unknown")
        self.assertEqual(self.case(1,2,window_proved=False).state,"unknown")
        self.assertEqual(replay_next(16,16,1),17)

    def test_reject(self):
        with self.assertRaises(ValueError):
            schedule(modulus=16,sampled=14,target=16,install=0,max_age=3,actual_age=2)
        self.assertEqual(schedule(modulus=16,sampled=14,target=1,install=1,
                                  max_age=3,actual_age=2).state,"unknown")


if __name__=="__main__":
    unittest.main(verbosity=2)
