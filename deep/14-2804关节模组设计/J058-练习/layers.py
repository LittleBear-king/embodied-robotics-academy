"""Fictional normalized artwork audit; not a PCB or fabrication utility."""
from dataclasses import dataclass, replace
from fractions import Fraction as F
from pathlib import Path


@dataclass(frozen=True)
class Box:
    cx: F
    cy: F
    width: F
    height: F

    def edges(self):
        if self.width <= 0 or self.height <= 0:
            raise ValueError("bad synthetic rectangle")
        return (self.cx-self.width/2, self.cx+self.width/2,
                self.cy-self.height/2, self.cy+self.height/2)


@dataclass(frozen=True)
class Pad:
    key: str
    copper: Box
    opening: Box
    paste: Box


SYMBOL = {"1": "FICT_ALPHA", "2": "FICT_BETA"}
EXPECTED_X = {"1": F(-5), "2": F(5)}


def rect(cx, width, height):
    return Box(F(cx), F(0), F(width), F(height))


BASE = tuple(Pad(key, rect(x, 4, 4), rect(x, 6, 6), rect(x, 2, 2))
             for key, x in EXPECTED_X.items())


def contains(outer, inner):
    a, b, c, d = outer.edges()
    w, x, y, z = inner.edges()
    return a <= w <= x <= b and c <= y <= z <= d


def audit(symbol, pads, *, view="paper-top"):
    if view != "paper-top":
        raise ValueError("paper view must first be normalized")
    found = {p.key for p in pads}
    result = {"identity": set(symbol) == found == set(SYMBOL) and
              len(pads) == len(found) and symbol == SYMBOL,
              "positions": set(symbol) == found and all(
                  EXPECTED_X.get(p.key) == p.copper.cx and p.copper.cy == 0 for p in pads),
              "opening_contains_copper": all(contains(p.opening, p.copper) for p in pads),
              "paste_within_copper": all(contains(p.copper, p.paste) for p in pads)}
    if not pads:
        return dict.fromkeys(result, False)
    return result


def draw():
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="600" height="260">',
             '<rect width="600" height="260" fill="#f8fafc"/>',
             '<g font-family="sans-serif" font-size="18" fill="#0f172a">',
             '<text x="20" y="34">Fictional top view, not printable artwork</text>',
             '<text x="20" y="226">Blue boundary: opening · gold: copper · green: paste</text>']
    for p in BASE:
        lines.append(f'<text x="{300+int(p.copper.cx)*24-6}" y="185">{p.key}</text>')
        for b, fill in ((p.opening, "#93c5fd"), (p.copper, "#fbbf24"), (p.paste, "#10b981")):
            a, c, y, z = map(float, b.edges())
            lines.append(f'<rect x="{300+a*12+float(b.cx)*12}" y="{100+y*12}" '
                         f'width="{(c-a)*12}" height="{(z-y)*12}" fill="{fill}"/>')
    lines.extend(['</g>', '</svg>'])
    Path(__file__).with_name("纸面三层图.svg").write_text("\n".join(lines)+"\n", encoding="utf-8")


if __name__ == "__main__":
    print("PAPER ONLY", audit(SYMBOL, BASE))
    a, b = BASE
    print("wrong paste", audit(SYMBOL, (replace(a, paste=rect(-4, 4, 4)), b)))
    print("mirror", audit(SYMBOL, (replace(a, copper=b.copper, opening=b.opening, paste=b.paste),
                                  replace(b, copper=a.copper, opening=a.opening, paste=a.paste))))
    draw()
