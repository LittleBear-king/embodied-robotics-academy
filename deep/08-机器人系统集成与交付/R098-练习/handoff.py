"""Offline rendering; no send or acceptance action."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
COMMON = ("artifact", "revision", "scope", "finding", "blocked_by", "next_owner", "stop_if")
DETAIL = {"lead": ("decision_needed",), "operator": ("entry", "expected", "negative")}

def render(record, audience):
    if audience not in DETAIL:
        raise ValueError("unsupported audience")
    if record.get("scope") != "synthetic_offline":
        raise ValueError("unsupported scope")
    required = COMMON + DETAIL[audience]
    if any(not isinstance(record.get(key), str) or not record[key].strip() for key in required):
        raise ValueError("missing evidence or instruction")
    return {"audience": audience, "common": {key: record[key] for key in COMMON},
            "details": {key: record[key] for key in DETAIL[audience]}, "sent": False, "approved": False}

if __name__ == "__main__":
    record = json.loads((ROOT / "record.json").read_text(encoding="utf-8"))
    print(json.dumps({audience: render(record, audience) for audience in DETAIL}, ensure_ascii=False, indent=2))
