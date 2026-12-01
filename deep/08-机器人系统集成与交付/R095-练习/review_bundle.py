"""Synthetic offline evidence review; no bundle code execution."""
import json
from pathlib import Path
from time import monotonic_ns

ROOT = Path(__file__).resolve().parent
STEPS = ("scope", "replay", "evidence")

def review(bundle, clock=monotonic_ns):
    expected = ["checked", "refused"]
    operations = {
        "scope": lambda: ("present", None) if bundle.get("scope") == "offline" else ("failed", "scope_not_offline"),
        "replay": lambda: ("missing", "trace_absent") if "trace" not in bundle else (("present", None) if bundle["trace"] == expected else ("failed", "unexpected_trace")),
        "evidence": lambda: ("missing", "manifest_absent") if "manifest" not in bundle else (("present", None) if bundle["manifest"] == {"source": "synthetic", "revision": "0"} else ("failed", "manifest_mismatch")),
    }
    report = []
    for step in STEPS:
        start = clock()
        state, detail = operations[step]()
        elapsed_ns = clock() - start
        if elapsed_ns < 0:
            raise ValueError("nonmonotonic clock")
        report.append(dict(step=step, state=state, detail=detail, elapsed_ns=elapsed_ns))
    return dict(eligible_offline=all(row["state"] == "present" for row in report),
                real_publication=False, steps=report)

if __name__ == "__main__":
    print(json.dumps({label: review(data) for label, data in json.loads((ROOT / "samples.json").read_text(encoding="utf-8")).items()}, indent=2, sort_keys=True))
