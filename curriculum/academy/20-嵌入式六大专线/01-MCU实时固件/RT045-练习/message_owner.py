from itertools import product
import json
import sys
import unittest


def simulate(events):
    generation = 1
    owner = "pool"
    out = []
    for op, actor, slot, given in events:
        if slot != "m" or given != generation:
            verdict = "wrong_identity"
        elif (owner, op, actor) == ("pool", "acquire", "sender"):
            verdict, owner = "ok", "sender"
        elif (owner, op, actor) == ("sender", "send_full", "sender"):
            verdict = "not_enqueued"
        elif (owner, op, actor) == ("sender", "publish", "sender"):
            verdict, owner = "ok", "queue"
        elif (owner, op, actor) == ("queue", "take", "receiver"):
            verdict, owner = "ok", "receiver"
        elif (owner, op, actor) in (("sender", "abort", "sender"),
                                    ("queue", "drop", "queue"),
                                    ("receiver", "return", "receiver")):
            verdict, owner, generation = "ok", "pool", generation+1
        else:
            verdict = "not_authorized"
        out.append((verdict, owner, generation))
    return out


WORDS = (
    (("acquire", "sender"), ("abort", "sender")),
    (("acquire", "sender"), ("publish", "sender"), ("drop", "queue")),
    (("acquire", "sender"), ("publish", "sender"), ("take", "receiver"), ("return", "receiver")),
)


def word_reference(events):
    prefix = ()
    generation = 1
    out = []
    for op, actor, slot, given in events:
        candidate = prefix + ((op, actor),)
        if given != generation or slot != "m":
            verdict = "wrong_identity"
        elif (op, actor) == ("send_full", "sender") and prefix == (("acquire", "sender"),):
            verdict = "not_enqueued"
        elif candidate in WORDS:
            generation += 1
            prefix = ()
            verdict = "ok"
        elif any(path[:len(candidate)] == candidate for path in WORDS):
            prefix = candidate
            verdict = "ok"
        else:
            verdict = "not_authorized"
        owner = ("pool", "sender", "queue", "receiver")[len(prefix)]
        out.append((verdict, owner, generation))
    return out


def e(op, actor, gen=1, slot="m"):
    return op, actor, slot, gen


def report():
    events = [
        e("acquire", "sender"), e("send_full", "sender"), e("return", "receiver"),
        e("publish", "sender"), e("abort", "sender"), e("take", "receiver"),
        e("drop", "queue"), e("return", "receiver", 0), e("return", "receiver", 1, "x"),
        e("return", "receiver"), e("return", "receiver"),
        e("acquire", "sender", 2), e("abort", "sender", 2),
    ]
    return dict(events=events, outcomes=simulate(events))


class Tests(unittest.TestCase):
    def test_examples(self):
        out = report()["outcomes"]
        self.assertEqual(out, [
            ("ok", "sender", 1), ("not_enqueued", "sender", 1),
            ("not_authorized", "sender", 1), ("ok", "queue", 1),
            ("not_authorized", "queue", 1), ("ok", "receiver", 1),
            ("not_authorized", "receiver", 1), ("wrong_identity", "receiver", 1),
            ("wrong_identity", "receiver", 1), ("ok", "pool", 2),
            ("wrong_identity", "pool", 2), ("ok", "sender", 2), ("ok", "pool", 3)
        ])

    def test_grid(self):
        alphabet = tuple(e(op, actor) for op, actor in
                         sorted({item for word in WORDS for item in word}))
        alphabet += (e("send_full", "sender"), e("return", "sender"), e("take", "receiver", 2),)
        n = 0
        for seq in product(alphabet, repeat=5):
            self.assertEqual(simulate(seq), word_reference(seq))
            n += 1
        self.assertEqual(n, 59049)

    def test_invalid(self):
        self.assertEqual(simulate([]), [])
        self.assertEqual(simulate([e("garbage", "sender")]), [("not_authorized", "pool", 1)])


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
