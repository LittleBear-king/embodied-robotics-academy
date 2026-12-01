"""Deterministic replay reduction of a fully synthetic state machine."""
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Event:
    ident: str
    time: int
    kind: str
    requires: tuple = ()


TRACE=(
    Event("boot",0,"boot"),
    Event("layout",1,"expect-layout",("boot",)),
    Event("noteA",2,"note"),
    Event("cmd",4,"motion-request",("layout",)),
    Event("view",5,"note"),
    Event("cancel",7,"cancel-request",("cmd",)),
    Event("noteB",8,"note"),
    Event("tick",9,"controller-tick",("cmd",)),
    Event("check",10,"observe",("tick",)),
    Event("log",11,"note"),
)
SEEDS=tuple(range(10))


def valid(trace):
    seen=set()
    t=-1
    for item in trace:
        if item.ident in seen or not set(item.requires)<=seen or item.time<t:
            return False
        seen.add(item.ident)
        t=item.time
    return True


def replay(trace, seed):
    if not valid(trace):
        return ("INVALID", "-")
    seen={x.kind:x for x in trace}
    if "observe" not in seen:
        return ("UNOBSERVED","-")
    if "cancel-request" not in seen:
        # A different failure at the same final observation; not the bug we want.
        return ("LATE_ACK",seen["observe"].ident)
    cancel=seen["cancel-request"].time
    tick=seen["controller-tick"].time
    if 0<=tick-cancel<=2 and seed%5!=0:
        return ("STALE_ACTION",seen["observe"].ident)
    return ("PASS",seen["observe"].ident)


def observation_vector(trace):
    return tuple(replay(trace,s) for s in SEEDS)


def matches(candidate, baseline):
    return valid(candidate) and observation_vector(candidate)==baseline


def simplify(trace):
    baseline=observation_vector(trace)
    if not valid(trace) or not any(x[0]=="STALE_ACTION" for x in baseline):
        raise ValueError("no valid baseline witnessing the selected symptom")
    current=trace
    attempts=0
    steps=[]
    i=0
    while i<len(current):
        removed=current[i]
        candidate=current[:i]+current[i+1:]
        attempts+=1
        if matches(candidate,baseline):
            steps.append(removed.ident)
            current=candidate
            i=0
        else:
            i+=1
    return current,tuple(steps),attempts


class ReplayTests(unittest.TestCase):
    def test_known_baseline_vector(self):
        vec=observation_vector(TRACE)
        self.assertEqual(vec.count(("STALE_ACTION","check")),8)
        self.assertEqual([j for j,e in enumerate(vec) if e[0]=="PASS"],[0,5])

    def test_failure_class_may_change_even_when_log_is_red(self):
        without_cancel=tuple(e for e in TRACE if e.ident!="cancel")
        self.assertEqual(replay(without_cancel,1),("LATE_ACK","check"))
        self.assertFalse(matches(without_cancel,observation_vector(TRACE)))

    def test_dependency_and_observation_protection(self):
        self.assertFalse(valid(tuple(e for e in TRACE if e.ident!="cmd")))
        no_observation=tuple(e for e in TRACE if e.ident!="check")
        self.assertTrue(valid(no_observation))
        self.assertEqual(replay(no_observation,1),("UNOBSERVED","-"))

    def test_reduction_preserves_time_symptom_and_matched_seed_vector(self):
        reduced,removals,_=simplify(TRACE)
        self.assertEqual(removals,("noteA","view","noteB","log"))
        self.assertEqual(tuple(e.ident for e in reduced),
                         ("boot","layout","cmd","cancel","tick","check"))
        self.assertEqual(tuple(e.time for e in reduced),(0,1,4,7,9,10))
        self.assertEqual(observation_vector(reduced),observation_vector(TRACE))

    def test_one_minimal_does_not_claim_global_minimum(self):
        reduced,_,_=simplify(TRACE)
        self.assertFalse(any(matches(reduced[:i]+reduced[i+1:],observation_vector(TRACE))
                             for i in range(len(reduced))))

    def test_same_class_count_does_not_mean_same_matched_seed_vector(self):
        vec=observation_vector(TRACE)
        rotated=vec[1:]+vec[:1]
        self.assertEqual(vec.count(("STALE_ACTION","check")),rotated.count(("STALE_ACTION","check")))
        self.assertNotEqual(vec,rotated)


if __name__=="__main__":
    unittest.main(verbosity=2)
