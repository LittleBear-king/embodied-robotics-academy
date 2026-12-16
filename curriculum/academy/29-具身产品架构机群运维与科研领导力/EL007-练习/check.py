from dataclasses import dataclass, replace
from fractions import Fraction

@dataclass(frozen=True)
class Contract:
    cell: Fraction = Fraction(2)
    frame: Fraction = Fraction(12)
    ink: str = "blue"
    border: int = 0
    optional_label: str = "L"
    enabled: bool = False
    memo: str = "first"
    placement_rule: int = 1
    color_word: str = "blue"

SCENES = ("left", "right", "optional")
COLUMN = {"left": 1, "right": 4, "optional": 2}

def projections(c, scene):
    active = scene != "optional" or c.enabled
    if not active:
        return {"scope": False}
    return {
        "scope": True,
        "geometry": (c.cell,c.frame,c.border,c.placement_rule),
        "ink": (c.ink,c.color_word),
        "caption": c.optional_label if scene == "optional" else "fixed",
    }

def evaluate(c, scene):
    if scene == "optional" and not c.enabled:
        return "inactive"
    slot = COLUMN[scene]
    x = c.cell*slot+c.border
    return x <= c.frame, x, c.ink, c.optional_label if scene == "optional" else "fixed"

def check_valid(c):
    if c.cell <= 0 or c.frame <= 0 or c.border < 0 or c.ink not in ("blue","yellow"):
        raise ValueError("fixture outside paper domain")

def compare(before, after):
    check_valid(before)
    check_valid(after)
    effects = {}
    for scene in SCENES:
        a,b = projections(before,scene), projections(after,scene)
        domain = set(a)|set(b)
        changed = tuple(sorted(k for k in domain if a.get(k) != b.get(k)))
        output_changed = evaluate(before,scene) != evaluate(after,scene)
        if output_changed and not changed:
            raise AssertionError("untracked dependency")
        effects[scene] = (changed,output_changed)
    return effects

def expect(label, got, expected):
    if got != expected:
        raise AssertionError(f"{label}: {got!r} vs {expected!r}")
    print(f"{label}: {got}")

def run():
    base = Contract()
    same_value = replace(base,cell=Fraction(4,2))
    expect("equivalent spelling", compare(base,same_value), compare(base,base))
    expect("memo is outside current claim",compare(base,replace(base,memo="reword")),compare(base,base))
    expect("dormant input is not an active observation", compare(base,replace(base,optional_label="R")),
           compare(base,base))
    active = replace(base,enabled=True,optional_label="R")
    expect("newly active scope needs fresh checks",compare(base,active)["optional"],
           (("caption","geometry","ink","scope"),True))
    expect("narrow caption change after activation",compare(active,replace(active,optional_label="Q"))["left"],
           ((),False))
    expect("geometry not inferred from unchanged pass",compare(base,replace(base,frame=Fraction(11)))["right"],
           (("geometry",),False))
    expect("larger geometry crosses actual bound",compare(base,replace(base,cell=Fraction(4)))["right"],
           (("geometry",),True))
    expect("ink-only edit leaves geometry key stable",compare(base,replace(base,ink="yellow"))["left"],
           (("ink",),True))
    expect("revised rule can invalidate equal numeric witness",
           compare(base,replace(base,placement_rule=2))["left"],(("geometry",),False))
    expect("wording changes semantic witness even if pigment appears unchanged",
           compare(base,replace(base,color_word="azure"))["left"],(("ink",),False))
    expect("scope removed is not old result now false",compare(active,base)["optional"],
           (("caption","geometry","ink","scope"),True))
    expect("projection survives reversible endpoint",compare(base,replace(active,enabled=False))["left"],
           ((),False))

if __name__ == "__main__":
    run()
