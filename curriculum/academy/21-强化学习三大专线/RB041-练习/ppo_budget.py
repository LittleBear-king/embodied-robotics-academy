"""Synthetic PPO accounting and objective arithmetic. No optimizer or simulator."""
from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


@dataclass(frozen=True)
class Config:
    lanes: int = 4
    horizon: int = 8
    tick_ms: int = 5
    repeat: int = 4
    batch: int = 8
    epochs: int = 3


def tally(c):
    if any(type(v) is not int or v <= 0 for v in vars(c).values()):
        raise ValueError("expected positive integers")
    rows = c.lanes * c.horizon
    complete, tail = divmod(rows, c.batch)
    if tail or not complete:
        raise ValueError("local contract requires rectangular minibatches")
    return {"policy_rows": rows, "physics_ticks": rows*c.repeat,
            "action_period_ms": c.tick_ms*c.repeat,
            "lane_window_ms": c.horizon*c.tick_ms*c.repeat,
            "sum_lane_ms": rows*c.tick_ms*c.repeat,
            "batches_per_epoch": complete, "planned_batches": complete*c.epochs,
            "planned_row_uses": rows*c.epochs}


def objective(old, new, advantage, eps):
    if not (0 < old <= 1 and 0 <= new <= 1 and 0 < eps < 1):
        raise ValueError("invalid probability or epsilon")
    ratio = F(new)/old
    clipped = min(1+eps, max(1-eps, ratio))
    return ratio, min(ratio*advantage, clipped*advantage)


def fixture():
    return Config(), Config(lanes=2, horizon=16, tick_ms=5, repeat=2)


def report():
    a, b = fixture()
    return {"version": "paper-ppo-v1", "time_unit": "ms", "probability_ratio_unit": "1",
            "advantage_unit": "reward", "A_config": vars(a), "B_config": vars(b),
            "A": tally(a), "B": tally(b),
            "upper_ratio_adv_pos_neg": [
                list(map(str, objective(F(1, 4), F(3, 8), z, F(1, 5)))) for z in (2, -2)]}


class Checks(unittest.TestCase):
    def test_same_count_not_same_model_time(self):
        a, b = (tally(c) for c in fixture())
        self.assertEqual((a["policy_rows"], b["policy_rows"]), (32, 32))
        self.assertEqual((a["action_period_ms"], b["action_period_ms"]), (20, 10))
        self.assertEqual((a["lane_window_ms"], b["lane_window_ms"]), (160, 160))
        self.assertEqual((a["sum_lane_ms"], b["sum_lane_ms"]), (640, 320))
        self.assertEqual((a["physics_ticks"], b["physics_ticks"]), (128, 64))

    def test_epochs_reuse_rows_not_interact(self):
        a = Config()
        self.assertEqual(tally(a)["planned_batches"], 12)
        twice = tally(replace(a, epochs=6))
        self.assertEqual((twice["policy_rows"], twice["planned_batches"],
                          twice["planned_row_uses"]), (32, 24, 192))

    def test_reject_bad_contract(self):
        for c in (Config(batch=6), Config(batch=33), Config(tick_ms=0),
                  Config(lanes=True), Config(repeat=-1)):
            with self.assertRaises(ValueError):
                tally(c)
        for old,new,eps in ((0, 1, F(1, 5)), (1, -1, F(1, 5)), (1, 1, 1)):
            with self.assertRaises(ValueError):
                objective(old,new,2,eps)

    def test_sign_and_boundary_cases(self):
        e = F(1, 5)
        for new, want_pos, want_neg in [(F(3, 8), F(12, 5), -3),
                                        (F(1, 8), 1, F(-8, 5)),
                                        (F(3, 10), F(12, 5), F(-12, 5)),
                                        (F(1, 5), F(8, 5), F(-8, 5))]:
            self.assertEqual(objective(F(1, 4), new, 2, e)[1], want_pos)
            self.assertEqual(objective(F(1, 4), new, -2, e)[1], want_neg)
        self.assertEqual(objective(1, 0, 0, e), (0, 0))

    def test_independent_one_sided_piecewise(self):
        for p, z, e in product(range(21), range(-3, 4), (F(1, 10), F(1, 5), F(3, 10))):
            r = F(p, 10)
            # Positive advantage is capped at upper ratio; negative has lower ratio floor.
            expected = z*(1+e) if z > 0 and r > 1+e else (
                       z*(1-e) if z < 0 and r < 1-e else z*r)
            self.assertEqual(objective(F(1, 2), F(p, 20), z, e), (r, expected))

    def test_independent_expanded_budget(self):
        for l, h, r, ms in product(range(1, 5), repeat=4):
            c = Config(l, h, ms, r, l, 2)
            ticks = [(i,j,k) for i in range(l) for j in range(h) for k in range(r)]
            ids = {(i,j) for i,j,_ in ticks}
            b = tally(c)
            self.assertEqual((b["physics_ticks"], b["policy_rows"], b["sum_lane_ms"]),
                             (len(ticks), len(ids), len(ticks)*ms))
            self.assertEqual(b["planned_row_uses"], 2*len(ids))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main(verbosity=2)
