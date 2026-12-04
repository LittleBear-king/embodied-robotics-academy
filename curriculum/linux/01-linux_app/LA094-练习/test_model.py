import itertools
import unittest
from model import load, replay


class QueueTests(unittest.TestCase):
    def test_fixed(self):
        d = load()
        self.assertEqual([replay(d["capacity"], d["events"], mode) for mode in d["modes"]], [
            dict(peak=2, accepted=["a","b"], rejected=["c"], handled=["a","b"], pending=[], missing=[]),
            dict(peak=2, accepted=["a","b","c"], rejected=[], handled=["b","c"], pending=[], missing=["a"]),
        ])

    def test_grid(self):
        for capacity, flags, mode in itertools.product((1,2,3), itertools.product((0,1), repeat=8), ("reject-new","silent-replace")):
            ledger, replay_input, peak = {}, [], 0
            for number, is_add in enumerate(flags):
                live = [i for i,v in ledger.items() if v == "waiting"]
                if is_add:
                    replay_input.append(["add", number])
                    if len(live) < capacity:
                        ledger[number] = "waiting"
                    elif mode == "reject-new":
                        ledger[number] = "refused"
                    else:
                        ledger[min(live)] = "lost"
                        ledger[number] = "waiting"
                else:
                    replay_input.append(["take"])
                    if live:
                        ledger[min(live)] = "handled"
                peak = max(peak, sum(s == "waiting" for s in ledger.values()))
            expected = {out:[i for i,s in ledger.items() if s == mark] for out,mark in
                        (("rejected","refused"),("missing","lost"),("pending","waiting"),("handled","handled"))}
            expected["accepted"] = [i for i,s in ledger.items() if s != "refused"]
            expected["peak"] = peak
            self.assertEqual(replay(capacity, replay_input, mode), expected)

    def test_no_drain_and_resume(self):
        self.assertEqual(replay(2, [["add","a"],["add","b"],["add","c"]], "reject-new")["pending"], ["a","b"])
        self.assertEqual(replay(1, [["take"],["add","a"],["take"],["add","b"]], "reject-new"),
                         dict(peak=1, accepted=["a","b"], rejected=[], handled=["a"], pending=["b"], missing=[]))
