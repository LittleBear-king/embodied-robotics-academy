"""Paper motor/body-drive-structure interface contracts; no actual qualification or setup."""
from dataclasses import dataclass, replace

OWNERS = {"capacity_proxy": "body", "drive_proxy": "drive", "support_proxy": "structure"}


@dataclass(frozen=True)
class Card:
    quantity: str
    owner: str
    version: str
    axis: str
    representation: str
    duration_role: str
    maximum: int | None


REQUESTS = tuple(
    Card(name, owner, "r1", "axis-paper-A", representation, "paper-window", target)
    for (name, owner), representation, target in zip(
        OWNERS.items(), ("signed-peak-proxy", "same-time-proxy", "local-frame-proxy"), (4, 5, 6), strict=True)
)
CLAIMS = tuple(replace(c, maximum=v) for c, v in zip(REQUESTS, (4, 7, 9), strict=True))
FIELDS = ("quantity", "owner", "version", "axis", "representation", "duration_role")


def assess(request, claim):
    if claim is None or claim.maximum is None or request.maximum is None:
        return "UNKNOWN_EVIDENCE"
    if any(getattr(request, f) != getattr(claim, f) for f in FIELDS) or OWNERS.get(claim.quantity) != claim.owner:
        return "INCOMPATIBLE_SCOPE"
    return "PAPER_MATCH" if request.maximum <= claim.maximum else "BELOW_PAPER_REQUEST"


def verify():
    assert tuple(assess(r, c) for r, c in zip(REQUESTS, CLAIMS, strict=True)) == ("PAPER_MATCH",) * 3
    # Independent hand comparison of each kept claim at its declared role and direction.
    assert tuple(c.maximum-r.maximum for r, c in zip(REQUESTS, CLAIMS, strict=True)) == (0, 2, 3)
    fake_peak = replace(CLAIMS[0], duration_role="single-peak", maximum=40)
    fake_representation = replace(CLAIMS[1], representation="different-axis-or-RMS", maximum=70)
    assert assess(REQUESTS[0], fake_peak) == "INCOMPATIBLE_SCOPE"
    assert assess(REQUESTS[1], fake_representation) == "INCOMPATIBLE_SCOPE"
    assert assess(REQUESTS[2], replace(CLAIMS[2], owner="body")) == "INCOMPATIBLE_SCOPE"
    assert assess(REQUESTS[2], replace(CLAIMS[2], maximum=5)) == "BELOW_PAPER_REQUEST"
    assert assess(REQUESTS[2], None) == "UNKNOWN_EVIDENCE"
    print("PASS: distinct three paper owners, first exact boundary, two high numbers rejected by scope, unknown retained")
    print("Paper capacities only. No actual drive, fit, rating, approval, compatibility or measurement.")


if __name__ == "__main__":
    verify()
