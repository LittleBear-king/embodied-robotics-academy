"""Pure reference ledger on deterministic invented event traces."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Item:
    seq:int
    kind:str
def verify(trace):
    pending=set()
    resolved=set()
    captured=set()
    previous=-1
    sleeping=False
    for step in trace:
        if type(step.seq) is not int or step.seq<0 or step.kind not in ("arrive","handle","carry","check","enter","wake"):
            raise ValueError("invalid trace entry")
        if step.kind=="arrive":
            if step.seq in resolved or step.seq in pending or step.seq<=previous:
                return "DUPLICATE_OR_OUT_OF_ORDER"
            pending.add(step.seq)
            previous=step.seq
        elif step.kind=="handle":
            if sleeping:
                return "HANDLED_WITHOUT_WAKE"
            if step.seq not in pending:
                return "NO_MATCHING_EVENT"
            pending.remove(step.seq)
            captured.discard(step.seq)
            resolved.add(step.seq)
        elif step.kind=="carry":
            if step.seq not in pending:return "NO_MATCHING_EVENT"
            captured.add(step.seq)
        elif step.kind=="enter":
            if sleeping:return "INVALID_STATE"
            if pending-captured:return "UNACCOUNTED_PENDING"
            sleeping=True
        elif step.kind=="wake":
            if not sleeping:return "INVALID_STATE"
            sleeping=False
    return "ACCOUNTED" if not pending else "PENDING_VISIBLE"
if __name__=="__main__":
    cases=[
      ([Item(1,"check"),Item(1,"arrive"),Item(0,"enter")],"UNACCOUNTED_PENDING"),
      ([Item(1,"check"),Item(1,"arrive"),Item(1,"carry"),Item(0,"enter")],"PENDING_VISIBLE"),
      ([Item(1,"arrive"),Item(1,"handle"),Item(0,"enter")],"ACCOUNTED"),
      ([Item(1,"arrive"),Item(1,"carry"),Item(0,"enter"),Item(0,"wake"),Item(1,"handle")],"ACCOUNTED"),
      ([Item(1,"arrive"),Item(1,"handle"),Item(1,"arrive")],"DUPLICATE_OR_OUT_OF_ORDER"),
      ([Item(1,"carry")],"NO_MATCHING_EVENT"),
      ([Item(0,"enter"),Item(1,"arrive"),Item(1,"handle")],"HANDLED_WITHOUT_WAKE"),
      ([Item(0,"wake")],"INVALID_STATE")]
    for trace,expected in cases:
        got=verify(trace)
        assert got==expected,(got,expected)
        print(got)
