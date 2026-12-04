"""Deterministic paper diagnostic. No interfaces or real clocks."""
import argparse
import json
from pathlib import Path


def sample(t, x, identity=None, epoch=7, role="observed", arrival=None):
    return dict(t=t, x=x, identity=t if identity is None else identity,
                epoch=epoch, role=role, arrival=t if arrival is None else arrival)


def judge(commands, observations, now):
    # Reviewed policy: matched epoch, exact synthetic coverage at ticks 2,4,6.
    # Arrival and acquisition are deliberately separate fields.
    fresh = [r for r in observations if r["role"] == "observed" and
             r["epoch"] == 7 and 0 <= r["t"] <= r["arrival"] <= now]
    seen = {}
    conflict = False
    for r in fresh:
        payload = (r["t"], r["x"])
        if r["identity"] in seen and seen[r["identity"]] != payload:
            conflict = True
        seen[r["identity"]] = payload
    groups = {t: [(k, x) for k, (u, x) in seen.items() if u == t]
              for t in (2, 4, 6)}
    conflict = conflict or any(len(g) > 1 for g in groups.values())
    missing = [t for t, g in groups.items() if not g]
    values = ([groups[t][0][1] for t in (2, 4, 6)]
              if not conflict and not missing else None)
    delta = None if values is None else values[-1] - values[0]
    span = None if values is None else max(values) - min(values)
    residual = None if values is None else abs(commands[-1] - values[-1])
    demand = commands[-1] - commands[0]
    if now < 6:
        status = "NOT_DUE"
    elif conflict:
        status = "UNKNOWN_CONFLICT"
    elif missing:
        status = "UNKNOWN_COVERAGE"
    elif all(abs(v - c) <= 1 for v, c in zip(values, commands)):
        status = "TRACKING" if demand else "HOLD"
    elif demand >= 4 and span <= 1 and residual > 1:
        status = "OBSERVED_STALL_SIGNATURE"
    else:
        status = "TRACKING_MISMATCH"
    return dict(status=status, demand=demand, sample_count=len(seen),
                missing=missing, values=values, delta=delta, span=span,
                residual=residual, naive_green=len(commands) == 3)


def report():
    move = [0, 4, 8]
    prove = lambda *v: [sample(t, x) for t, x in zip((2, 4, 6), v)]
    cases = [
        ("moves", move, prove(0, 4, 8), 6),
        ("flat_new", move, prove(0, 0, 0), 6),
        ("flat_replayed", move, [sample(2, 0, arrival=t) for t in (2, 4, 6)], 6),
        ("hold", [0, 0, 0], prove(0, 0, 0), 6),
        ("hold_wrong", [3, 3, 3], prove(0, 0, 0), 6),
        ("before_due", move, prove(0, 0, 0), 5),
        ("delayed", move, [*prove(0, 0), sample(6, 0, arrival=7)], 6),
        ("delayed_review", move, [*prove(0, 0), sample(6, 0, arrival=7)], 7),
        ("wrong_epoch", move, [sample(t, 0, epoch=6) for t in (2, 4, 6)], 6),
        ("receipt_echo", move, [sample(t, x, role="receipt") for t, x in
                                zip((2, 4, 6), move)], 6),
        ("jitter_boundary", move, prove(0, 1, 0), 6),
        ("returned", move, prove(0, 5, 0), 6),
        ("conflict", move, [*prove(0, 4, 8), sample(6, 3)], 6),
        ("another_id_same_slot", move, [*prove(0, 4, 8), sample(6, 8, identity=9)], 6),
        ("within_tolerance", move, prove(1, 3, 7), 6),
        ("under_excitation", [0, 1, 3], prove(0, 0, 0), 6),
        ("shifted_plateau", move, prove(8, 8, 8), 6),
        ("reverse_order", move, prove(0, 4, 8)[::-1], 6),
    ]
    return dict(kind="BF087-paper-v1", results=[
        dict(case=name, commands=cmd, now=now, observations=obs, **judge(cmd, obs, now))
        for name, cmd, obs, now in cases])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--new-dir", type=Path)
    a = p.parse_args()
    content = json.dumps(report(), sort_keys=True, indent=2) + "\n"
    if a.new_dir is None:
        print(content, end="")
    else:
        a.new_dir.mkdir()
        (a.new_dir / "report.json").write_text(content, encoding="utf-8")
