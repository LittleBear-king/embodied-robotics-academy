"""Independent strict TSV/interval referee for classroom fixtures."""
from collections import Counter
from csv import reader
from io import StringIO
from pathlib import Path
import re
import unittest

HEADER = ["component", "domain", "role", "kind", "stable_uj"]
APPROVED = {"logic", "sense", "link", "aux"}
FIXTURE = Path(__file__).with_name("domains.tsv")

def audit(source):
    lines = reader(StringIO(source), delimiter="\t", strict=True)
    if next(lines, None) != HEADER:
        raise ValueError("header")
    records = []
    for raw in lines:
        if len(raw) != len(HEADER) or any(not c or c.strip() != c for c in raw):
            raise ValueError("row")
        uid, domain, role, kind, amount = raw
        if domain not in APPROVED or kind not in {"consumer", "boundary"}:
            raise ValueError("classification")
        if not re.fullmatch(r"0|[1-9][0-9]{0,11}", amount):
            raise ValueError("amount")
        records.append((uid, domain, kind, int(amount)))
    if any(n > 1 for n in Counter(r[0] for r in records).values()):
        raise ValueError("duplicate")
    consumer_domains = {d for _, d, k, _ in records if k == "consumer"}
    consumers = {d: sum(a for _, g, k, a in records if g == d and k == "consumer")
                 for d in sorted(consumer_domains)}
    boundaries = {u: a for u, _, k, a in records if k == "boundary"}
    return consumers, boundaries, sum(consumers.values()), APPROVED - consumer_domains

def loss_interval(incoming, outgoing, stored, comparable):
    if not comparable or stored is None:
        return None
    pairs = (incoming, outgoing, stored)
    if any(len(q) != 2 or any(type(n) is not int for n in q) or q[0] > q[1] for q in pairs):
        raise ValueError("invalid interval")
    if incoming[0] < 0 or outgoing[0] < 0:
        raise ValueError("unsigned flow")
    return (incoming[0]-outgoing[1]-stored[1],
            incoming[1]-outgoing[0]-stored[0])

class RefereeTests(unittest.TestCase):
    def test_fixture(self):
        want = ({"link":92,"logic":220,"sense":130},{"supply_stage":500},442,{"aux"})
        text = FIXTURE.read_text(encoding="utf-8")
        self.assertEqual(audit(text), want)
        header, *lines = text.splitlines()
        self.assertEqual(audit("\n".join([header, *reversed(lines)])), want)

    def test_zero_and_unknown(self):
        h = "\t".join(HEADER) + "\n"
        self.assertEqual(audit(h+"name\taux\trole\tconsumer\t0\n"),
                         ({"aux":0},{},0,{"logic","link","sense"}))

    def test_invalid_tsv(self):
        h = "\t".join(HEADER) + "\n"
        items = [h.replace("component","domain"),
                 h+"x\taux\tx\tconsumer\n",
                 h+"x\taux\tx\tconsumer\t0\tspill\n",
                 h+"x\taux\tx\tconsumer\t+0\n",
                 h+"x\taux\tx\tconsumer\t０\n",
                 h+"x\taux\tx\tconsumer\t1.0\n",
                 h+"x\taux\tx\tconsumer\t-1\n",
                 h+"x\taux\tx\tconsumer\t00\n",
                 h+"x\taux\t \tconsumer\t0\n",
                 h+"x\tunknown\tx\tboundary\t0\n",
                 h+"x\taux\tx\tboundary\t0\nx\tlogic\tx\tconsumer\t0\n"]
        for text in items:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    audit(text)

    def test_difference_and_loss(self):
        i, o = (492,508), (436,448)
        for change, expected in [((0,0),(44,72)),((15,20),(24,57)),
                                 ((-10,-5),(49,82)),(None,None)]:
            self.assertEqual(loss_interval(i,o,change,True),expected)
        self.assertIsNone(loss_interval(i,o,(0,0),False))
        self.assertEqual(loss_interval((4,4),(5,5),(0,0),True),(-1,-1))
        with self.assertRaises(ValueError):
            loss_interval((508,492),o,(0,0),True)

if __name__ == "__main__":
    unittest.main()
