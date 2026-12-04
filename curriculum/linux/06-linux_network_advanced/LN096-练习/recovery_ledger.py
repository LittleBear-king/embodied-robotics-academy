"""Paper model, no external effects or I/O. Destination atomicity is a model assumption."""
from dataclasses import dataclass, replace
from itertools import permutations, product
import json
import sys
import unittest

PLAN=("alpha","bravo","charlie")


@dataclass(frozen=True)
class State:
    checkpoint: int
    durable: tuple | None
    ack: tuple = ()
    epoch: str = "paper-1"


def reopen(state):
    return replace(state,ack=())


def checked(state, plan):
    if state.epoch!="paper-1" or type(state.checkpoint) is not int or not 0<=state.checkpoint<=len(plan):
        return "INVALID_SNAPSHOT",None
    if state.durable is None:
        return "UNKNOWN_LEDGER",None
    rows={}
    for seq,payload in state.durable:
        if type(seq) is not int or not 1<=seq<=len(plan) or seq in rows or payload!=plan[seq-1]:
            return "IDENTITY_CONFLICT",None
        rows[seq]=payload
    if any(seq not in rows for seq in range(1,state.checkpoint+1)):
        return "CHECKPOINT_AHEAD_OF_EVIDENCE",None
    return "READY",rows


def advance(state, plan):
    label,by=checked(state,plan)
    if by is None:
        return label,state
    front=state.checkpoint
    while front+1 in by:
        front+=1
    return label,replace(state,checkpoint=front)


def recover(state, plan, order=None):
    s=reopen(state)
    label,by=checked(s,plan)
    if by is None:
        return label,s,()
    if order is None:
        order=tuple(range(s.checkpoint+1,len(plan)+1))
    if any(type(v) is not int or not s.checkpoint<v<=len(plan) for v in order):
        raise ValueError("order outside allowed replay suffix")
    seen=[]
    for seq in order:
        if seq in by:
            seen.append((seq,"already_committed"))
        else:
            # In the model, effect and its dedup identity appear together in this one step.
            by[seq]=plan[seq-1]
            seen.append((seq,"commit_once"))
        s=replace(s,durable=tuple(sorted(by.items())))
        label,s=advance(s,plan)
    label,s=advance(s,plan)
    return ("CONVERGED" if s.checkpoint==len(plan) else "PARTIAL_VALID"),s,tuple(seen)


def weakness(state, plan):
    # Negative case: blindly append a second effect after replaying ACK-unconfirmed work.
    assert state.durable is not None
    return tuple(seq for seq,_ in state.durable)+tuple(range(state.checkpoint+1,len(plan)+1))


def fixed_cases():
    one=((1,PLAN[0]),)
    two=(*one,(2,PLAN[1]))
    before=State(1,one)
    after_effect=State(1,two)
    after_ack=State(1,two,(2,))
    after_front=State(2,two,(2,))
    rogue=State(2,one)
    hole=State(1,(*one,(3,PLAN[2])))
    lost=State(1,None,(2,))
    def pack(s,order=None):
        label,s2,actions=recover(s,PLAN,order)
        return {"initial_checkpoint":s.checkpoint,"initial_ack":s.ack,"actions":actions,
                "recovered_checkpoint":s2.checkpoint,"durable":s2.durable,"label":label}
    return {"before_effect":pack(before),"after_effect_before_ack":pack(after_effect),
        "after_ack_before_checkpoint":pack(after_ack),"after_checkpoint":pack(after_front),
        "checkpoint_ahead":pack(rogue),"out_of_order_complete":pack(hole),
        "out_of_order_gap_only":pack(hole,()),"unknown_destination":pack(lost),
        "weak_duplicate_after_effect": weakness(after_effect,PLAN),
        "weak_skip_after_early_checkpoint": weakness(rogue,PLAN)}


class Tests(unittest.TestCase):
    def test_fixed(self):
        r=fixed_cases()
        for k in ("before_effect","after_effect_before_ack","after_ack_before_checkpoint","after_checkpoint",
                  "out_of_order_complete"):
            self.assertEqual(r[k]["label"],"CONVERGED")
            self.assertEqual(r[k]["durable"],tuple(enumerate(PLAN,1)))
            self.assertEqual(r[k]["recovered_checkpoint"],3)
        self.assertEqual(r["before_effect"]["actions"][0],(2,"commit_once"))
        self.assertEqual(r["after_effect_before_ack"]["actions"][0],(2,"already_committed"))
        self.assertEqual(r["after_effect_before_ack"]["actions"],r["after_ack_before_checkpoint"]["actions"])
        self.assertEqual(r["checkpoint_ahead"]["label"],"CHECKPOINT_AHEAD_OF_EVIDENCE")
        self.assertEqual(r["out_of_order_gap_only"]["recovered_checkpoint"],1)
        self.assertEqual(r["unknown_destination"]["label"],"UNKNOWN_LEDGER")
        self.assertEqual(r["unknown_destination"]["actions"],())
        self.assertEqual(r["weak_duplicate_after_effect"],(1,2,2,3))
        self.assertEqual(r["weak_skip_after_early_checkpoint"],(1,3))

    def test_prefix_exhaustive(self):
        for bits,front in product(product((0,1),repeat=4),range(5)):
            plan=tuple(f"p{i}" for i in range(4))
            durable=tuple((i+1,v) for i,v in enumerate(plan) if bits[i])
            s=State(front,durable)
            stable=next((i for i,b in enumerate(bits) if not b),4)
            tag,advanced=advance(s,plan)
            if front>stable:
                self.assertEqual(tag,"CHECKPOINT_AHEAD_OF_EVIDENCE")
                self.assertEqual(advanced,s)
            else:
                self.assertEqual(advanced.checkpoint,stable)
                label,new,act=recover(s,plan)
                self.assertEqual(label,"CONVERGED")
                self.assertEqual(new.durable,tuple(enumerate(plan,1)))
                self.assertEqual(sum(v=="commit_once" for _,v in act),4-sum(bits))
                self.assertEqual(recover(new,plan)[2],())

    def test_order_and_partial_recovery(self):
        for order in permutations((1,2,3)):
            s=State(0,())
            for seq in order:
                label,s,_=recover(s,PLAN,(seq,))
                self.assertIn(label,("CONVERGED","PARTIAL_VALID"))
                own={k for k,_ in s.durable}
                self.assertEqual(s.checkpoint,next((n-1 for n in range(1,4) if n not in own),3))
            self.assertEqual(s.durable,tuple(enumerate(PLAN,1)))

    def test_bad_scope_and_identity(self):
        for state,expected in ((State(True,()),"INVALID_SNAPSHOT"),(State(0,(),epoch="old"),"INVALID_SNAPSHOT"),
            (State(0,((1,"other"),)),"IDENTITY_CONFLICT"),
            (State(0,((1,"alpha"),(1,"alpha"))),"IDENTITY_CONFLICT")):
            label,_,act=recover(state,PLAN)
            self.assertEqual(label,expected)
            self.assertEqual(act,())


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(fixed_cases(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
