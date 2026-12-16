"""Fictional school anthology handoff cards, no external inputs."""
from dataclasses import dataclass, replace

@dataclass(frozen=True)
class Card:
    item: str = "map-2"
    assignee: str = "Lin"
    accepted_by: str = ""
    result: str = ""
    reviewed_by: str = ""
    review_item: str = ""
    scope: str = "B"

def status(c):
    if not c.assignee:
        return "unassigned"
    if c.accepted_by != c.assignee:
        return "awaiting acceptance"
    if not c.result:
        return "assigned, unfinished"
    if not c.reviewed_by or c.reviewed_by == c.assignee or c.review_item != c.item:
        return "awaiting independent review"
    return "closed within stated scope"

def check(label, actual, expected):
    if actual != expected:
        raise AssertionError(f"{label}: {actual!r} != {expected!r}")
    print(f"{label}: {actual}")

base = Card()
accepted = replace(base, accepted_by="Lin")
worked = replace(accepted, result="paired page and index")
closed = replace(worked, reviewed_by="Ming", review_item="map-2")
check("proposal is not acceptance", status(base), "awaiting acceptance")
check("missing assignee", status(replace(base, assignee="")), "unassigned")
check("different signature", status(replace(base, accepted_by="Ming")), "awaiting acceptance")
check("receipt is not deliverable", status(accepted), "assigned, unfinished")
check("author result is not reviewed", status(worked), "awaiting independent review")
check("self review not independent", status(replace(worked, reviewed_by="Lin", review_item="map-2")), "awaiting independent review")
check("earlier item is wrong witness", status(replace(worked, reviewed_by="Ming", review_item="map-1")), "awaiting independent review")
check("current item independently reviewed", status(closed), "closed within stated scope")
check("closed scope does not expand", closed.scope, "B")
check("original card unchanged", (base.accepted_by, base.result, base.reviewed_by), ("", "", ""))
