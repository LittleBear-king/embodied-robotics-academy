"""Finite discrete paper scheduler: no threads, ROS, service calls or wall clock."""
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Task:
    name: str
    group: str
    ready: int
    waits_in_slot: str | None = None
    eligible_after: str | None = None


def run(tasks, policy, slots, horizon=5):
    if type(slots) is not int or slots < 1 or type(horizon) is not int or horizon < 1:
        raise ValueError("positive paper limits required")
    pending={t.name:t for t in tasks}
    if len(tasks)!=len(pending):
        raise ValueError("duplicate names")
    if any(p not in ("exclusive","reentrant") for p in policy.values()):
        raise ValueError("unlisted group policy")
    for t in tasks:
        if (t.group not in policy or type(t.ready) is not int or t.ready<0
            or any(x is not None and x not in pending for x in (t.waits_in_slot,t.eligible_after))):
            raise ValueError("invalid synthetic tasks")
    held={}
    finished=set()
    trace=[]
    for tick in range(horizon):
        for k,t in tuple(held.items()):
            if t.waits_in_slot in finished:
                del held[k]
                finished.add(k)
                trace.append((tick,k,"UNBLOCK_AND_FINISH"))
        occupied={t.group for t in held.values() if policy[t.group]=="exclusive"}
        left=slots-len(held)
        this_round=[]
        for k,t in tuple(pending.items()):
            if t.ready>tick or (t.eligible_after is not None and t.eligible_after not in finished):
                continue
            reasons=[]
            if left<=0:
                reasons.append("NO_SLOT")
            if t.group in occupied:
                reasons.append("GROUP_BUSY")
            if reasons:
                trace.append((tick,k,"+".join(reasons)))
                continue
            left-=1
            if policy[t.group]=="exclusive":
                occupied.add(t.group)
            del pending[k]
            if t.waits_in_slot is not None and t.waits_in_slot not in finished:
                held[k]=t
                trace.append((tick,k,"WAIT_AND_HOLD"))
            else:
                this_round.append(k)
                trace.append((tick,k,"DO_AND_FINISH_AT_ROUND_END"))
        finished.update(this_round)
    return tuple(trace),finished,tuple(held),tuple(pending)


def basic(reply_group="A"):
    return (Task("caller","A",0,waits_in_slot="reply"),Task("reply",reply_group,1))


class Checks(unittest.TestCase):
    def test_same_exclusive_group_stalls_with_free_slot(self):
        trace,done,held,pending=run(basic(),{"A":"exclusive"},2)
        self.assertEqual((done,held,pending),(set(),("caller",),("reply",)))
        self.assertIn((1,"reply","GROUP_BUSY"),trace)
        self.assertEqual(trace[0],(0,"caller","WAIT_AND_HOLD"))

    def test_two_groups_and_reentrant_with_enough_slots(self):
        predicted=((0,"caller","WAIT_AND_HOLD"),(1,"reply","DO_AND_FINISH_AT_ROUND_END"),
                   (2,"caller","UNBLOCK_AND_FINISH"))
        for jobs,g in ((basic("B"),{"A":"exclusive","B":"exclusive"}),
                       (basic(),{"A":"reentrant"})):
            trace,done,held,pending=run(jobs,g,2)
            self.assertEqual(trace,predicted)
            self.assertEqual((done,held,pending),({"caller","reply"},(),()))

    def test_one_slot_stalls_despite_compatible_groups(self):
        for jobs,g in ((basic("B"),{"A":"exclusive","B":"exclusive"}),
                       (basic(),{"A":"reentrant"})):
            trace,done,held,pending=run(jobs,g,1)
            self.assertIn((1,"reply","NO_SLOT"),trace)
            self.assertEqual(done,set())

    def test_shared_pool_used_up_by_two_independent_waiters(self):
        jobs=(Task("caller","A",0,waits_in_slot="reply"),
              Task("other","B",0,waits_in_slot="other_reply"),
              Task("reply","C",1),Task("other_reply","C",1))
        g={"A":"exclusive","B":"exclusive","C":"reentrant"}
        t,d,h,p=run(jobs,g,2)
        self.assertEqual((d,h,p),(set(),("caller","other"),("reply","other_reply")))
        self.assertIn((1,"reply","NO_SLOT"),t)
        self.assertEqual(run(jobs,g,3)[1],{"caller","other","reply","other_reply"})

    def test_async_continuation_yields_same_group_and_single_slot(self):
        jobs=(Task("submit","A",0),Task("reply","A",1),
              Task("continue","A",0,eligible_after="reply"))
        t,d,h,p=run(jobs,{"A":"exclusive"},1)
        self.assertEqual((d,h,p),({"submit","reply","continue"},(),()))
        self.assertEqual([x[:2] for x in t],[(0,"submit"),(1,"reply"),(2,"continue")])

    def test_temporarily_not_ready_is_not_proof_of_deadlock(self):
        jobs=(Task("late","A",3),)
        self.assertEqual(run(jobs,{"A":"exclusive"},1,horizon=2)[1],set())
        self.assertEqual(run(jobs,{"A":"exclusive"},1,horizon=4)[1],{"late"})

    def test_unknown_contract_rejected(self):
        for j,g in ((basic(),{"A":"shared"}),((Task("a","A",0,waits_in_slot="missing"),),
                                             {"A":"reentrant"})):
            with self.assertRaises(ValueError):
                run(j,g,2)


if __name__=="__main__":
    for label,j,g,k in (
        ("same exclusive",basic(),{"A":"exclusive"},2),
        ("same reentrant",basic(),{"A":"reentrant"},2),
        ("two groups one slot",basic("B"),{"A":"exclusive","B":"exclusive"},1)):
        t,d,h,p=run(j,g,k,horizon=3)
        print("PAPER",label,list(t),"done",sorted(d),"held",h,"pending",p)
    unittest.main(verbosity=2)
