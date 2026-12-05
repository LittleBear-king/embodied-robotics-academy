from dataclasses import dataclass
from fractions import Fraction as Q

@dataclass(frozen=True)
class Scene:
    width: int
    opening: int
    shift: int = 0
    scale: int = 2
    mask: tuple[int,int] | None = None
    tint: str = 'blue'

@dataclass(frozen=True)
class Labels:
    margin: Q
    fits: bool
    projected_bounds: tuple[Q,Q]
    visible: tuple[Q,Q] | None
    marker_projected: Q
    marker_visible: bool
    render_token: str

def build(scene):
    if (any(type(n) is not int for n in (scene.width,scene.opening,scene.shift,scene.scale))
            or min(scene.width,scene.opening,scene.scale) <= 0):
        raise ValueError('invalid classroom units')
    if scene.mask is not None and (not isinstance(scene.mask, tuple) or len(scene.mask) != 2
             or any(type(x) is not int for x in scene.mask) or scene.mask[0] > scene.mask[1]):
        raise ValueError('invalid digital mask')
    w = Q(scene.width,2)
    lo, hi = ((x-scene.shift)*scene.scale for x in (-w,w))
    left, right = max(lo,-8), min(hi,8)
    visible = (left,right) if left <= right else None
    uncovered = scene.mask is None or not scene.mask[0] <= hi <= scene.mask[1]
    margin = Q(scene.opening-scene.width,2)
    return Labels(margin, margin > 0, (lo,hi), visible, hi,
                  -8 <= hi <= 8 and uncovered, scene.tint)

def audit_change(before, after):
    # Scope: paper parameters only. Dynamic and semantics are fixed/not evaluated.
    change = set()
    if (before.width,before.opening) != (after.width,after.opening):
        change.add('world_geometry')
    if (before.shift,before.scale) != (after.shift,after.scale):
        change.add('projection')
    if before.mask != after.mask:
        change.add('digital_obstruction')
    if before.tint != after.tint:
        change.add('appearance')
    return frozenset(change)
