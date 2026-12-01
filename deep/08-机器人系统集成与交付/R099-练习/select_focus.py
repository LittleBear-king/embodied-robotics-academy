"""Illustrative evidence-practice prioritization; no professional qualification."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent

def select(rows, budget):
    if type(budget) is not int or budget < 0:
        raise ValueError("invalid budget")
    seen = set()
    scored, held = [], {}
    for row in rows:
        label = row["id"]
        if label in seen:
            raise ValueError("duplicate id")
        seen.add(label)
        weight, cover, hours = (row[key] for key in ("consequence", "coverage", "hours"))
        if any(type(v) is not int for v in (weight, cover, hours)) or not (1 <= weight <= 5 and 0 <= cover <= 3 and hours > 0):
            raise ValueError("invalid rubric")
        if not row["prerequisites"]:
            held[label] = "prerequisites"
        elif hours > budget:
            held[label] = "budget"
        elif cover == 3:
            held[label] = "no_gap"
        else:
            scored.append((weight * (3 - cover), label))
    if not scored:
        return {"selected": None, "tied": [], "held": held, "qualification": False}
    top = max(score for score, _ in scored)
    tied = sorted(label for score, label in scored if score == top)
    return {"selected": tied[0] if len(tied) == 1 else None,
            "tied": tied if len(tied) > 1 else [], "held": held, "qualification": False}

if __name__ == "__main__":
    print(json.dumps(select(json.loads((ROOT / "focus.json").read_text(encoding="utf-8")), 8), indent=2, ensure_ascii=False))
