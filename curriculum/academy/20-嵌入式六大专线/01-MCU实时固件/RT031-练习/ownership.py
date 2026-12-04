from dataclasses import dataclass
from itertools import product
import json
import sys
import unittest


@dataclass(frozen=True)
class State:
    direction: str
    buffer_id: str
    generation: int
    phase: str = "prepare"


def move(s, event):
    op, actor, buffer_id, generation = event
    if (buffer_id, generation) != (s.buffer_id, s.generation):
        return s, False
    phase = None
    if s.phase == "prepare":
        if s.direction == "TX" and (op, actor) == ("fill", "cpu"):
            phase = "ready"
        elif s.direction == "RX" and (op, actor) == ("reserve", "cpu"):
            phase = "ready"
    elif s.phase == "ready" and (op, actor) == ("grant", "cpu"):
        phase = "device"
    elif s.phase == "device":
        expected = "read" if s.direction == "TX" else "write"
        if (op, actor) == (expected, "engine"):
            phase = "commit"
    elif s.phase == "commit" and (op, actor) == ("complete", "engine"):
        phase = "returned"
    elif s.phase == "returned" and (op, actor) == ("visible", "cpu"):
        phase = "visible"
    elif s.phase == "visible":
        expected = "recycle" if s.direction == "TX" else "consume"
        if (op, actor) == (expected, "cpu"):
            return State(s.direction, s.buffer_id, s.generation + 1), True
    if phase is None:
        return s, False
    return State(s.direction, s.buffer_id, s.generation, phase), True


def protocol(direction):
    if direction == "TX":
        return (("fill", "cpu"), ("grant", "cpu"), ("read", "engine"),
                ("complete", "engine"), ("visible", "cpu"), ("recycle", "cpu"))
    if direction == "RX":
        return (("reserve", "cpu"), ("grant", "cpu"), ("write", "engine"),
                ("complete", "engine"), ("visible", "cpu"), ("consume", "cpu"))
    raise ValueError("unknown direction")


def walk(direction, events):
    state = State(direction, "A", 1)
    output = []
    for event in events:
        state, accepted = move(state, event)
        output.append(accepted)
    return output, state


def reference(direction, events):
    word = protocol(direction)
    index = 0
    yes = []
    for op, actor, buffer_id, generation in events:
        epoch, pos = divmod(index, len(word))
        accepted = buffer_id == "A" and generation == 1 + epoch and (op, actor) == word[pos]
        yes.append(accepted)
        index += accepted
    return yes


def event(op, actor, gen=1, key="A"):
    return op, actor, key, gen


def report():
    out = {}
    for mode in ("TX", "RX"):
        word = protocol(mode)
        mixed = [event(*word[0]), event(*word[1]), event(*word[2], 1, "B"),
                 event(*word[2]), event(*word[3], 0), event(*word[3]),
                 event(*word[5]), event(*word[4]), event(*word[5]),
                 event(*word[3]), event(*word[0], 2)]
        decisions, state = walk(mode, mixed)
        out[mode] = dict(events=mixed, accepted=decisions, phase=state.phase,
                         generation=state.generation)
    return out


class Tests(unittest.TestCase):
    def test_examples(self):
        for vals in report().values():
            self.assertEqual(vals["accepted"], [
                True, True, False, True, False, True, False, True, True, False, True])
            self.assertEqual(vals["generation"], 2)
            self.assertEqual(vals["phase"], "ready")

    def test_mutation_every_boundary(self):
        count = 0
        alphabet = {entry for mode in ("TX", "RX") for entry in protocol(mode)}
        for mode in ("TX", "RX"):
            word = protocol(mode)
            valid = [event(*pair, gen=g) for g in (1, 2) for pair in word]
            for i, (pair, g, name) in product(
                    range(len(valid) + 1), product(sorted(alphabet), range(4), ("A", "B"))):
                mutation = event(*pair, gen=g, key=name)
                for stream in (valid[:i] + [mutation] + valid[i:],
                               valid[:i] + [mutation] + valid[i+1:],
                               valid[:i] + valid[i+1:]):
                    self.assertEqual(walk(mode, stream)[0], reference(mode, stream))
                    count += 1
        self.assertEqual(count, 5616)

    def test_denials_are_read_only(self):
        for mode in ("TX", "RX"):
            s = State(mode, "A", 1)
            for pair in protocol(mode):
                for e in (event(*pair, gen=0), event(*pair, gen=2), event(*pair, key="B")):
                    self.assertEqual(move(s, e), (s, False))
                s, yes = move(s, event(*pair))
                self.assertTrue(yes)
            self.assertEqual(s, State(mode, "A", 2))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
