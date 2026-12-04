"""Synthetic feature controls only; no audio, render, or perception modelling."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q

BASE_PATH = (0, 2, 4, 2, 0)
BASE_PEAK = max(BASE_PATH)


@dataclass(frozen=True)
class Trial:
    name: str
    level_proxy: int
    pitch_proxy: int
    duration_ms: int
    focus: str
    authorized: bool = True
    ceiling: int = 6


CASES = (
    Trial("plain", 5, 0, 100, "plain"),
    Trial("focus_same_all", 5, 0, 100, "marked"),
    Trial("pitch_only", 5, 4, 100, "plain"),
    Trial("duration_only", 5, 0, 160, "plain"),
    Trial("loud_only", 8, 0, 100, "plain"),
    Trial("equal_level_focus_cues", 5, 4, 160, "marked"),
    Trial("unknown", 5, 4, 160, "unknown"),
    Trial("not_authorized", 5, 0, 100, "marked", False),
    Trial("limited_headroom", 5, 0, 100, "marked", True, 5),
)


def peaks(t):
    if t.focus not in ("plain", "marked", "unknown") or t.ceiling < BASE_PEAK or t.duration_ms <= 0:
        raise ValueError("invalid synthetic trial")
    loud_only = BASE_PEAK + 2 * max(t.level_proxy - 5, 0)
    naive_mix = loud_only + abs(t.pitch_proxy) + max((t.duration_ms - 100)//20, 0)
    request = 2 if t.focus == "marked" and t.authorized else 0
    guarded = min(t.ceiling, BASE_PEAK + request)
    return loud_only, naive_mix, guarded


def trajectory(duration_ms, peak):
    return tuple((Q(i * duration_ms, 4), Q(v * peak, BASE_PEAK))
                 for i, v in enumerate(BASE_PATH))


def audit():
    expected = ((4,4,4), (4,4,6), (4,8,4), (4,7,4), (10,10,4),
                (4,11,6), (4,11,4), (4,4,4), (4,4,5))
    result = tuple((case, peaks(case)) for case in CASES)
    assert tuple(p for _, p in result) == expected
    assert len({(t.level_proxy,t.pitch_proxy,t.duration_ms) for t in CASES[:2]}) == 1
    assert peaks(replace(CASES[0], focus="marked")) == peaks(CASES[1])
    assert peaks(replace(CASES[1], focus="plain")) == peaks(CASES[0])
    # Clipping the baseline does not remove its wrong source of emphasis.
    assert min(CASES[4].ceiling, peaks(CASES[4])[0]) == 6 > peaks(CASES[4])[2]
    for trial, (_, _, guarded) in result:
        path = trajectory(trial.duration_ms, guarded)
        assert path[0] == (0, 0) and path[-1] == (trial.duration_ms, 0)
        assert max(x[1] for x in path) == guarded <= trial.ceiling
    assert trajectory(100, 4)[2] == (50, 4) and trajectory(160, 4)[2] == (80, 4)
    for bad in (replace(CASES[0], duration_ms=0), replace(CASES[0], ceiling=3),
                replace(CASES[0], focus="guessed")):
        try:
            peaks(bad)
        except ValueError:
            continue
        raise AssertionError("invalid case accepted")
    return result


if __name__ == "__main__":
    print("SYNTHETIC FEATURE VALUES ONLY - no audio or listening results")
    print("case\tlevel_proxy\tpitch_proxy\tduration_ms\tfocus\tgrant\tceiling\tloud_only\tnaive_mix\tguarded")
    for t, p in audit():
        print(t.name, t.level_proxy, t.pitch_proxy, t.duration_ms, t.focus,
              t.authorized, t.ceiling, *p, sep="\t")
    print("checks passed")
