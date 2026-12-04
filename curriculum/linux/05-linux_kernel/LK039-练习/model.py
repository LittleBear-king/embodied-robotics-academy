"""Two independent teaching models: bounded counter wrap and nominal tick grids."""
import json
from pathlib import Path

def _integers(*v):
    return all(type(x) is int for x in v)

def counter_delta(modulus, start, end, low, high):
    if not (_integers(modulus, start, end, low, high) and modulus > 1
            and 0 <= start < modulus and 0 <= end < modulus and 0 <= low <= high):
        raise ValueError("counter")
    residue = (end - start) % modulus
    first = max(0, (low - residue + modulus - 1) // modulus)
    last = (high - residue) // modulus
    count = max(0, last - first + 1)
    label = "inconsistent" if count == 0 else "unique" if count == 1 else "ambiguous"
    return {"state": label, "candidates": count,
            "least": residue + first * modulus if count else None,
            "greatest": residue + last * modulus if count else None}

def timer(period, phase, start, delay, dispatch, finish, suppress):
    if not (_integers(period, phase, start, delay, dispatch, finish) and period > 0
            and 0 <= phase < period and start >= 0 and delay >= 0
            and type(suppress) is bool):
        raise ValueError("timer")
    deadline = start + delay
    periodic = deadline + (phase - deadline) % period
    selected = deadline if suppress else periodic
    if not selected <= dispatch <= finish:
        raise ValueError("endpoint order")
    # Number of nominal background grid points in [start, dispatch].
    # A programmed one-shot event is not counted as a periodic grid point.
    first = start + (phase - start) % period
    count = 0 if suppress or first > dispatch else 1 + (dispatch - first) // period
    return {"deadline": deadline, "periodic_eligible": periodic, "selected": selected,
            "dispatch": dispatch, "finish": finish, "eligibility_slip": selected-deadline,
            "dispatch_slip": dispatch-selected, "service": finish-dispatch,
            "e2e_lateness": finish-deadline, "background_grid_points": count}

def report():
    f = Path(__file__).with_name("cases.json")
    cas = json.loads(f.read_text(encoding="utf-8"))
    return {"counter":{k:counter_delta(*v) for k,v in cas["counter"].items()},
            "timer":{k:timer(*v) for k,v in cas["timer"].items()}}

if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, ensure_ascii=False))
