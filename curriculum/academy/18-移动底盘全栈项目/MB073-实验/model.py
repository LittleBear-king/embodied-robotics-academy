from fractions import Fraction as F
from pathlib import Path
import json


def evaluate(cards, enter=F(2), leave=F(3), angle=F(1,20), dwell=2):
    if not (0 <= enter <= leave and 0 <= angle <= F(1,2) and dwell >= 1):
        raise ValueError("invalid classroom thresholds")
    target, phase, run = None, "point", 0
    rows = []
    for tag, x, y, desired, current in cards:
        if not isinstance(tag, str) or not tag:
            raise ValueError("missing exercise goal identity")
        if target != tag:
            target, phase, run = tag, "point", 0
        if None in (x,y,desired,current):
            run = 0
            rows.append((phase,None,None,run,None))
            continue
        x, y, desired, current = map(F,(x,y,desired,current))
        d2 = x*x+y*y
        delta = (desired-current+F(1,2)) % 1-F(1,2)
        if phase == "point" and d2 <= enter*enter:
            phase = "heading"
        elif phase == "heading" and d2 > leave*leave:
            phase = "point"
        run = run + 1 if d2 <= enter*enter and abs(delta) <= angle else 0
        # Optional lateral side only for a target in the forward half-plane.
        side = (y>0)-(y<0) if x>0 else None
        # Here synthetic x/y are declared body-frame relative coordinates.
        rows.append((phase,str(delta),side,run,run>=dwell))
    return rows


if __name__ == "__main__":
    fixtures=json.loads(Path(__file__).with_name("cases.json").read_text())
    report={key:evaluate(value) for key,value in fixtures.items()}
    report["single"]=evaluate(fixtures["band"],leave=F(2))
    print(json.dumps(report,sort_keys=True))
