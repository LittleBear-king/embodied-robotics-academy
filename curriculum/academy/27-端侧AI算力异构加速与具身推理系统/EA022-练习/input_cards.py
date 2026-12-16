import json
from fractions import Fraction

ROLES = ("swatch", "tag")
PROFILES = {
    "small": ((1, 1, 2, 3), (1, 2)),
    "large": ((1, 2, 2, 3), (1, 4)),
}
CARD = {"ids": ROLES, "shapes": PROFILES["small"],
        "layouts": ("NHWC", "NF"), "types": ("u8", "i16"),
        "channels": ("red", "green", "blue"), "owner": "outside",
        "sample_domain": "raw"}
PIXEL = (17, 31, 55)
MEAN = (1, 3, 7)
SCALE = (2, 4, 8)


def require(ok, error):
    if not ok:
        raise ValueError(error)


def audit(card):
    tests = (
        ("roles", card["ids"] == ROLES),
        ("joint_profile", card["shapes"] in PROFILES.values()),
        ("axis_order", card["layouts"] == ("NHWC", "NF")),
        ("types", card["types"] == ("u8", "i16")),
        ("channels", card["channels"] == ("red", "green", "blue")),
        ("owner", card["owner"] == "outside"),
        ("sample_domain", card["sample_domain"] == "raw"),
    )
    return [k for k, ok in tests if not ok]


def affine(pixel):
    return tuple((Fraction(x) - m)/s
                 for x, m, s in zip(pixel, MEAN, SCALE))


def main():
    mutants = (
        ("baseline", CARD, []),
        ("roles", dict(CARD, ids=ROLES[::-1]), ["roles"]),
        ("layout", dict(CARD, layouts=("NCHW", "NF")), ["axis_order"]),
        ("pair", dict(CARD, shapes=(PROFILES["small"][0], PROFILES["large"][1])),
         ["joint_profile"]),
        ("channels", dict(CARD, channels=CARD["channels"][::-1]), ["channels"]),
        ("owner", dict(CARD, owner="both"), ["owner"]),
        ("domain", dict(CARD, sample_domain="normalized"), ["sample_domain"]),
        ("types", dict(CARD, types=("i16", "u8")), ["types"]),
    )
    verdicts = {}
    for name, card, expected in mutants:
        actual = audit(card)
        require(actual == expected, name)
        verdicts[name] = actual
    expect = (Fraction(8), Fraction(7), Fraction(6))
    require(affine(PIXEL) == expect, "hand result")
    require(affine(PIXEL[::-1]) != expect, "value permutation")
    require(affine(expect) != expect, "double transform")
    print(json.dumps({"cards": verdicts, "witness": list(map(str, expect)),
                      "profiles": sorted(PROFILES)}, sort_keys=True))


if __name__ == "__main__":
    main()
