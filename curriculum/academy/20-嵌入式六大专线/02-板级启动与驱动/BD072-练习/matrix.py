"""Offline symbolic state matrix; no system or device interfaces."""
from dataclasses import dataclass

WORLDS = (
    ("power",(False,False,False,False)),
    ("power",(False,False,False,True)),
    ("reset",(True,False,False,True)),
    ("reset",(True,False,True,True)),
    ("jump",(True,False,False,True)),
    ("jump",(True,True,True,True)),
)

@dataclass(frozen=True)
class Evidence:
    fields: tuple
    window: str
    same_scope: bool | None


def infer(evidence):
    if (len(evidence.fields)!=4
            or any(v is not None and type(v) is not bool for v in (*evidence.fields,evidence.same_scope))):
        raise ValueError("invalid fictional witness")
    if evidence.window!="W" or evidence.same_scope is not True:
        return "no-scope",()
    allowed=tuple(dict.fromkeys(label for label,row in WORLDS
                                if all(seen is None or seen is possible
                                       for seen,possible in zip(evidence.fields,row))))
    return ("conflict" if not allowed else "one-in-model" if len(allowed)==1 else "ambiguous",allowed)
