from dataclasses import dataclass, replace
import unittest


@dataclass(frozen=True)
class State:
    stack: tuple = ("A",)
    enabled: tuple = ("A","B","C","D")
    local_masks: tuple = (("A",("B",)),)
    global_mask: tuple = ()
    verified: bool = True


RANK={"A":2,"B":1,"C":2,"D":3}
GOLD=(("A","already-active"),("B","masked"),("C","priority-blocked"),("D","allowed"))


def classify(state, incoming):
    names=set(RANK)
    if (incoming not in names or not set(state.stack)<=names
            or len(set(state.stack))!=len(state.stack)
            or not set(state.enabled)<=names or not set(state.global_mask)<=names
            or len(dict(state.local_masks))!=len(state.local_masks)
            or any(k not in names or not set(v)<=names for k,v in state.local_masks)
            or any(RANK[b]<=RANK[a] for a,b in zip(state.stack,state.stack[1:]))):
        raise ValueError("unsupported snapshot")
    if not state.verified:
        return "unknown"
    if incoming not in state.enabled:
        return "disabled"
    if incoming in state.stack:
        return "already-active"
    mask=set(state.global_mask)
    for frame in state.stack:
        mask.update(dict(state.local_masks).get(frame,()))
    if incoming in mask:
        return "masked"
    if state.stack and RANK[incoming]<=RANK[state.stack[-1]]:
        return "priority-blocked"
    return "allowed"


def pick(state, pending):
    if len(set(pending))!=len(pending):
        raise ValueError("duplicate pending identity")
    accepted=[name for name in pending if classify(state,name)=="allowed"]
    return min(accepted,key=lambda name:(-RANK[name],name),default=None)


class Tests(unittest.TestCase):
    def test_matrix(self):
        s=State()
        self.assertEqual(tuple((n,classify(s,n)) for n in RANK),GOLD)
        self.assertEqual(classify(replace(s,local_masks=()),"B"),"priority-blocked")
        self.assertEqual(classify(replace(s,global_mask=("D",)),"D"),"masked")
        self.assertEqual(classify(replace(s,stack=("A","D")),"B"),"masked")
        self.assertEqual(classify(replace(s,stack=("D",)),"B"),"priority-blocked")

    def test_global_and_pending(self):
        b=replace(State(),stack=(),local_masks=(),global_mask=("D",))
        self.assertEqual(pick(b,("D","C","A","B")),"A")
        self.assertEqual(pick(replace(b,global_mask=()),("D","C","A","B")),"D")
        self.assertEqual(classify(replace(b,enabled=("A",)),"D"),"disabled")
        self.assertIsNone(pick(replace(b,verified=False),("D",)))

    def test_invalid(self):
        for state in (replace(State(),stack=("A","C")),replace(State(),stack=("A","A")),
                      replace(State(),local_masks=(("A",("Z",)),))):
            with self.assertRaises(ValueError):
                classify(state,"B")
        with self.assertRaises(ValueError):
            pick(State(),("D","D"))


if __name__=="__main__":
    unittest.main(verbosity=2)
