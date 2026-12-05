"""Z018: exact arithmetic for imaginary classroom cards, no inputs or devices."""
import argparse
import json
from fractions import Fraction as Q
from pathlib import Path


def derive(cells):
    """Recover the additive coefficients, and a corner interaction diagnostic."""
    low0, high0, low2, high2 = cells
    b = (low0 + high0) / Q(2)
    dt = ((low2 - low0) + (high2 - high0)) / Q(4)
    temp = ((high0 - low0) + (high2 - low2)) / Q(8)
    interaction = (high2 - low2) - (high0 - low0)
    return b, dt, temp, interaction


def run():
    coeff = derive((-1, 5, 1, 7))
    b, dt, temp, interaction = coeff
    # The stable-support qualification is intentionally not a general interpolation grant.
    cards = (
        ("same_batch", Q(0), Q(2), Q(2), Q(5), "stable", True, True),
        ("late_high", Q(2), Q(2), Q(2), Q(7), "stable", True, True),
        ("history_cold", Q(1), Q(1), Q(-4), Q(3,4), "challenge", True, True),
        ("history_hot", Q(1), Q(1), Q(4), Q(27,4), "challenge", True, True),
        ("wrong_channel", Q(1), Q(1), Q(4), Q(27,4), "challenge", False, True),
        ("no_reference", Q(1), Q(1), Q(4), None, "challenge", True, False),
        ("out_of_domain", Q(2), Q(3), Q(3), Q(9), "stable", True, True),
        ("no_history", Q(1), Q(1), None, Q(27,4), "challenge", True, True),
        ("stable_unwitnessed", Q(1), Q(1), Q(1), Q(9,2), "stable", True, True),
        ("boundary_control", Q(0), Q(-2), Q(-2), Q(-1,2), "stable", True, True),
    )
    records = {}
    bound = Q(1,2)
    for label, t, a, previous_body, observed, role, same_channel, reference in cards:
        status = "stable_check"
        if not same_channel:
            status = "unknown_temperature_channel"
        elif not reference or observed is None:
            status = "unknown_reference"
        elif not (0 <= t <= 2 and -2 <= a <= 2):
            status = "outside_rectangle"
        elif role == "challenge" and previous_body is None:
            status = "unknown_initial_thermal_state"
        elif role == "challenge":
            status = "frozen_model_challenge"
        elif (t, a) not in {(0, -2), (0, 2), (2, -2), (2, 2)}:
            status = "unwitnessed_stable_cell"
        if status not in {"stable_check", "frozen_model_challenge"}:
            records[label] = dict(status=status, static_residual=None, state_residual=None,
                                  static_exceeds=None, state_exceeds=None)
            continue
        state = (previous_body + a) / 2
        fixed_residual = observed - (b + dt*t + temp*a)
        state_residual = observed - (b + dt*t + temp*state)
        records[label] = dict(status=status, static_residual=str(fixed_residual),
                              state_residual=str(state_residual),
                              static_exceeds=abs(fixed_residual) > bound,
                              state_exceeds=abs(state_residual) > bound)
    scan1 = [(t, 2*t-2, -1+4*t) for t in (0, 1, 2)]
    # Two coefficient allocations generate identical warm-up observations.
    twins = [(str(Q(-1)+4*t), str(3+2*(2*t-2))) for t,a,y in scan1]
    return dict(coeff=[str(x) for x in coeff], warmup_twins=twins,
                records=records, threshold=str(bound))


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--new-dir", type=Path, required=True)
    target = cli.parse_args().new_dir
    target.mkdir()
    (target/"report.json").write_text(json.dumps(run(), indent=2, sort_keys=True)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
