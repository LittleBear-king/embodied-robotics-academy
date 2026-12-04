"""Symbolic evidence only. No hardware, numeric addresses or dump parsing."""
from dataclasses import dataclass

KINDS={"precise-data","imprecise-data","entry","exit","fetch","mixed",None}
SYMBOLS={"地点甲","地点乙","旧地点","新地点","指令甲","指令乙","当前指令","另一指令",None}

@dataclass(frozen=True)
class Card:
    same_scope: bool | None
    kind: str | None
    valid_location: bool | None
    location: str | None
    frame: bool | None
    image: bool | None
    instruction: str | None


def assess(card):
    for f in (card.same_scope,card.valid_location,card.frame,card.image):
        if f is not None and type(f) is not bool:
            raise ValueError("invalid tri-state witness")
    if card.kind not in KINDS or card.location not in SYMBOLS or card.instruction not in SYMBOLS:
        raise ValueError("unexpected fixture token")
    if card.same_scope is not True:
        return None,None
    location=None
    instruction=None
    if card.kind == "precise-data" and card.valid_location is True:
        location=card.location
    if card.kind in {"precise-data","fetch"} and card.frame is True and card.image is True:
        instruction=card.instruction
    return location,instruction
