from dataclasses import dataclass, replace
import unittest


@dataclass(frozen=True)
class Episode:
    scope: str
    fault: str
    state: str
    slots: tuple
    recovery_action: int | None = None


def classify(ep):
    if not ep.scope or ep.fault not in ("confirmed", "suspected", "unknown") \
       or ep.state not in ("violated", "normal", "unknown"):
        raise ValueError("invalid dictionary field")
    if not ep.slots or any(x not in ("ok", "late", "unknown") for x in ep.slots):
        raise ValueError("invalid slots")
    if ep.recovery_action is not None and not 0 <= ep.recovery_action < len(ep.slots):
        raise ValueError("invalid action marker")
    failures = tuple(i for i,x in enumerate(ep.slots) if x == "late")
    holes = tuple(i for i,x in enumerate(ep.slots) if x == "unknown")
    service = "failure" if failures else "unknown" if holes else "met"
    recovery = "not-demonstrated"
    if failures:
        tail = ep.slots[failures[-1]+1:]
        recovery = "observed-restored" if len(tail) >= 2 and tail[-2:] == ("ok","ok") else "unverified"
    return ep.scope, ep.fault, ep.state, service, recovery, failures, holes


BASE = Episode("face-response", "suspected", "violated", ("ok","late","unknown","ok","ok"), 2)


class Tests(unittest.TestCase):
    def test_baseline(self):
        self.assertEqual(classify(BASE), ("face-response","suspected","violated","failure",
                                         "observed-restored",(1,),(2,)))

    def test_separation(self):
        for fault in ("confirmed", "suspected", "unknown"):
            ep=replace(BASE,fault=fault,slots=("ok","ok"),recovery_action=None)
            self.assertEqual(classify(ep)[3:5],("met","not-demonstrated"))
        ep=replace(BASE,state="unknown",slots=("ok","unknown","ok"),recovery_action=1)
        self.assertEqual(classify(ep)[3:5],("unknown","not-demonstrated"))
        self.assertEqual(classify(replace(BASE,recovery_action=None)),classify(BASE))

    def test_recovery_boundaries(self):
        for slots in (("late","ok","unknown"),("late","ok"),("late","ok","ok","late")):
            self.assertEqual(classify(replace(BASE,slots=slots,recovery_action=None))[4],"unverified")
        self.assertEqual(classify(replace(BASE,slots=("late","ok","unknown","ok","ok")))[4],
                         "observed-restored")
        with self.assertRaises(ValueError):
            classify(replace(BASE,slots=("pass",)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
