"""Paper-only positions and witnesses. No transport, hardware or vendor framing."""
from dataclasses import dataclass
from fractions import Fraction as Q

JOINTS = {
    "chalk-A": ("paper-hinge", 512, -1, 4, Q(-3), Q(2)),
    "chalk-B": ("paper-hinge", 520, +1, 8, Q(-2), Q(3)),
}


def unpack(data):
    if type(data) is not bytes:
        return "bad-container", None
    if len(data) != 2:
        return "bad-width", None
    n = data[0] + 256 * data[1]
    return ("decoded", n) if n < 1024 else ("reserved-count", None)


def classify(data, version):
    state, n = unpack(data)
    if n is None:
        return state, None, None, "unknown"
    if version not in JOINTS:
        return "unknown-mount", n, None, "unknown"
    _, origin, sign, density, low, high = JOINTS[version]
    angle = Q(sign * (n-origin), density)
    return "decoded", n, angle, "inside" if low <= angle <= high else "outside"


def paper_target(angle, version):
    if type(angle) not in (Q, int):
        return "bad-unit-value", None
    if version not in JOINTS:
        return "unknown-mount", None
    _, origin, sign, density, low, high = JOINTS[version]
    n = origin + sign * density * angle
    if Q(n).denominator != 1:
        return "off-grid", None
    if not 0 <= n < 1024:
        return "reserved-count", None
    if not low <= angle <= high:
        return "outside-fixture", None
    return "paper-eligible", int(n)


@dataclass(frozen=True)
class Record:
    role: str
    version: str
    joint: str
    run: str
    request: str
    clock: str
    event: int
    received: int
    data: bytes


def compare(target, view):
    if (target.role, view.role) != ("intent", "synthetic-observation"):
        return "role", None
    if (target.version, target.joint, target.run, target.request, target.clock) != (
            view.version, view.joint, view.run, view.request, view.clock):
        return "identity", None
    spec = JOINTS.get(target.version)
    if spec is None or target.joint != spec[0]:
        return "mount-not-applicable", None
    if not target.event <= view.event <= target.event + 5 or view.received < view.event:
        return "window", None
    ts, _, ta, tm = classify(target.data, target.version)
    vs, _, va, _ = classify(view.data, view.version)
    if ts != "decoded" or vs != "decoded" or tm != "inside":
        return "evidence", None
    return "paper-residual", va - ta
