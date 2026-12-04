from itertools import product
import unittest
from model import load, replay


class Cases(unittest.TestCase):
    def test_examples(self):
        for fixture in load():
            with self.subTest(case=fixture["name"]):
                r = replay(fixture)
                self.assertEqual([r[k] for k in ("status","attempts","effects","observed")] +
                                 [[[row[i] for i in (0,1,3,6)] for row in r["trace"]]],fixture["expected"])
                self.assertTrue(all(row[2] == ["caption",8,"blue"] for row in r["trace"]))

    def test_all_paper_schedules(self):
        modes = ["drop-before","drop-after","reply","deny","unverified-read"]
        for schedule in product(modes,repeat=3):
            terminal = next((i for i,x in enumerate(schedule) if x in ("deny","reply")),None)
            prefix = schedule if terminal is None else schedule[:terminal+1]
            effects = int(any(x in ("drop-after","reply","unverified-read") for x in prefix))
            expected = ("budget-exhausted" if terminal is None else
                        "blocked" if prefix[-1] == "deny" else "equal")
            r = replay(dict(wanted="green",initial="blue",generation=10,attempts=schedule))
            self.assertEqual((r["status"],r["attempts"],r["effects"]),(expected,len(prefix),effects))
            self.assertEqual(r["observed"],"green" if expected=="equal" else None)

    def test_ambiguity(self):
        cases = {f["name"]:f for f in load()}
        a,b = [replay(cases[x]) for x in ("lost-before","lost-after")]
        self.assertEqual([a["trace"][0][i] for i in (0,1,2,3,6)],
                         [b["trace"][0][i] for i in (0,1,2,3,6)])
        self.assertNotEqual(a["trace"][0][5],b["trace"][0][5])

    def test_invalid_fixtures(self):
        baseline = load()[0]
        for edits in (dict(generation=True),dict(wanted="red"),dict(attempts=["reply"]),
                      dict(attempts=["reply","reply","missing"])):
            with self.assertRaises(ValueError):
                replay({**baseline,**edits})


if __name__ == "__main__":
    unittest.main()
