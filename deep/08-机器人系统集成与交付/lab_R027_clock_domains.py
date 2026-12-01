"""Synthetic clock-domain replay only: no ROS, real clock, network or device."""
from dataclasses import dataclass
from enum import Enum, auto
import unittest


@dataclass(frozen=True)
class Stamp:
    domain: str
    epoch: str
    ms: int

    def elapsed_from(self, start):
        if (self.domain, self.epoch) != (start.domain, start.epoch):
            raise ValueError("incompatible clock domain or epoch")
        diff = self.ms - start.ms
        if diff < 0:
            raise ValueError("time reversed within the same epoch")
        return diff


class Result(Enum):
    INITIAL = auto()
    ADVANCE = auto()
    HOLD = auto()
    RESET = auto()


@dataclass
class Replay:
    jump_ms: int
    previous: Stamp | None = None
    generation: int = 0
    integrated_ms: int = 0

    def __post_init__(self):
        if self.jump_ms <= 0:
            raise ValueError("jump threshold must be positive")

    def step(self, sample):
        if sample.domain != "sim" or not sample.epoch:
            raise ValueError("replay requires simulation time and source epoch")
        old = self.previous
        if old is None:
            self.previous = sample
            self.generation += 1
            return Result.INITIAL
        rollback_or_source_change = sample.epoch != old.epoch or sample.ms < old.ms
        gap = sample.ms - old.ms
        self.previous = sample
        if rollback_or_source_change or gap > self.jump_ms:
            self.generation += 1
            self.integrated_ms = 0
            return Result.RESET
        if gap == 0:
            return Result.HOLD
        self.integrated_ms += gap
        return Result.ADVANCE


def health_timeout(now, last_heartbeat, bound_ms):
    if bound_ms <= 0:
        raise ValueError("watchdog bound must be positive")
    if now.domain != "steady" or last_heartbeat.domain != "steady":
        raise ValueError("health watchdog needs a host-local steady clock")
    return now.elapsed_from(last_heartbeat) >= bound_ms


class ReplayChecks(unittest.TestCase):
    def test_pause_keeps_integrator_but_not_host_watchdog(self):
        replay = Replay(jump_ms=200)
        received = Stamp("steady", "process-1", 9000)
        self.assertEqual(replay.step(Stamp("sim", "bag", 0)), Result.INITIAL)
        self.assertEqual(replay.step(Stamp("sim", "bag", 10)), Result.ADVANCE)
        self.assertEqual(replay.step(Stamp("sim", "bag", 10)), Result.HOLD)
        self.assertEqual(replay.integrated_ms, 10)
        self.assertFalse(health_timeout(Stamp("steady", "process-1", 9029), received, 30))
        self.assertTrue(health_timeout(Stamp("steady", "process-1", 9030), received, 30))

    def test_rewind_flushes_and_never_integrates_across_it(self):
        replay = Replay(200)
        for ms in (500, 510):
            replay.step(Stamp("sim", "bag", ms))
        self.assertEqual(replay.step(Stamp("sim", "bag", 100)), Result.RESET)
        self.assertEqual((replay.generation, replay.integrated_ms), (2, 0))
        self.assertEqual(replay.step(Stamp("sim", "bag", 104)), Result.ADVANCE)
        self.assertEqual(replay.integrated_ms, 4)

    def test_big_forward_jump_and_source_swap_reset_independently(self):
        replay = Replay(200)
        replay.step(Stamp("sim", "bag-a", 100))
        self.assertEqual(replay.step(Stamp("sim", "bag-a", 300)), Result.ADVANCE)
        self.assertEqual(replay.step(Stamp("sim", "bag-a", 501)), Result.RESET)
        self.assertEqual(replay.step(Stamp("sim", "bag-b", 501)), Result.RESET)
        self.assertEqual((replay.generation, replay.integrated_ms), (3, 0))

    def test_mixed_clock_or_process_epoch_is_rejected(self):
        steady = Stamp("steady", "process-1", 1000)
        with self.assertRaisesRegex(ValueError, "steady"):
            health_timeout(Stamp("wall", "utc", 1020), steady, 30)
        with self.assertRaisesRegex(ValueError, "epoch"):
            health_timeout(Stamp("steady", "process-2", 1020), steady, 30)
        with self.assertRaisesRegex(ValueError, "reversed"):
            health_timeout(Stamp("steady", "process-1", 999), steady, 30)

    def test_non_positive_limits_are_refused_at_the_boundary(self):
        with self.assertRaisesRegex(ValueError, "jump threshold"):
            Replay(0)
        with self.assertRaisesRegex(ValueError, "watchdog bound"):
            health_timeout(Stamp("steady", "process-1", 10),
                           Stamp("steady", "process-1", 8), -1)

    def test_same_sim_trace_independent_of_wall_or_steady_spacing(self):
        def replay_rows(rows):
            replay = Replay(200)
            return [(replay.step(Stamp("sim", "bag", ms)), replay.integrated_ms)
                    for ms, _, _ in rows]
        early = [(10, 2_000, 200), (20, 1_900, 201), (20, 3_000, 202), (40, 4_000, 203)]
        late = [(10, 12_000, 5), (20, 13_000, 100), (20, 14_000, 400), (40, 17_000, 450)]
        self.assertEqual(replay_rows(early), replay_rows(late))
        self.assertEqual(replay_rows(early)[-1], (Result.ADVANCE, 30))


if __name__ == "__main__":
    unittest.main(verbosity=2)
