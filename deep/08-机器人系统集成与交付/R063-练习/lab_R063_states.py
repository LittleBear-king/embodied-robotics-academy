"""Paper-puppet stop-state vocabulary. No command path or hardware."""
from dataclasses import dataclass, replace
import unittest


@dataclass(frozen=True)
class Witness:
    session: str = "paper-round"
    tick: int = 10
    still: bool = False
    hold_visible: bool = False
    source_mark_off: bool = False


def classify(intent, witness, current_tick=10):
    if intent not in ("settle", "hold", "disconnect"):
        raise ValueError("undefined classroom intent")
    if witness is None or witness.session != "paper-round":
        return "unknown"
    if not 0 <= current_tick - witness.tick <= 1:
        return "unknown"
    if intent == "settle":
        return "settled" if witness.still else "not-proved"
    if intent == "hold":
        return "held" if witness.still and witness.hold_visible else "not-proved"
    return "source-mark-off" if witness.source_mark_off else "not-proved"


class Tests(unittest.TestCase):
    def test_request_not_completion(self):
        for intent in ("settle", "hold", "disconnect"):
            self.assertEqual(classify(intent, None), "unknown")

    def test_settled_does_not_prove_held(self):
        w = Witness(still=True)
        self.assertEqual(classify("settle", w), "settled")
        self.assertEqual(classify("hold", w), "not-proved")
        self.assertEqual(classify("hold", replace(w, hold_visible=True)), "held")

    def test_source_mark_is_not_stationary(self):
        w = Witness(source_mark_off=True)
        self.assertEqual(classify("disconnect", w), "source-mark-off")
        self.assertEqual(classify("settle", w), "not-proved")

    def test_stale_future_wrong_session(self):
        for w in (Witness(tick=8, still=True), Witness(tick=11, still=True),
                  Witness(session="other", still=True)):
            self.assertEqual(classify("settle", w), "unknown")
        self.assertEqual(classify("settle", Witness(tick=9, still=True)), "settled")

    def test_invalid_intent(self):
        with self.assertRaises(ValueError):
            classify("assume-safe", Witness())


if __name__ == "__main__":
    unittest.main(verbosity=2)
