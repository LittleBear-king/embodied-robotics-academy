from itertools import product
import unittest
from plan_model import Card, Report, assess

AXES = ("board","policy","readable","provenance","scenario")

def create(values, identity="paper-A"):
    return tuple(Card(identity,key,value) for key,value in zip(AXES,values))

class Review(unittest.TestCase):
    def test_world_oracle(self):
        worlds = tuple(product((False,True), repeat=5))
        lookup = {frozenset((False,)):"blocked",
                  frozenset((True,False)):"pending",
                  frozenset((True,)):"ready_for_review"}
        totals = [0,0,0]
        for point in product(("yes","no","unknown"), repeat=5):
            maybe = [world for world in worlds
                     if all(word == "unknown" or (word == "yes") == bit
                            for word, bit in zip(point,world))]
            possible = frozenset(all(world) for world in maybe)
            expected = lookup[possible]
            outcome = assess("paper-A",create(point))
            self.assertEqual(outcome.result,expected)
            self.assertEqual(assess("paper-A",tuple(reversed(create(point)))), outcome)
            totals[("blocked","pending","ready_for_review").index(outcome.result)] += 1
        self.assertEqual(totals,[211,31,1])

    def test_retains_missing_and_blockers(self):
        self.assertEqual(assess("paper-A",create(("yes","no","unknown","no","unknown"))),
                         Report("blocked",("policy","provenance"),("readable","scenario")))
        self.assertEqual(assess("paper-A",create(("yes","yes","yes","yes"))),
                         Report("pending",(),("scenario",)))
        self.assertEqual(assess("paper-A",create(("yes",)*5)),
                         Report("ready_for_review",(),()))

    def test_valid_refinements(self):
        count = 0
        for point in product(("yes","no","unknown"), repeat=5):
            before = assess("paper-A",create(point)).result
            for i, old in enumerate(point):
                if old != "unknown":
                    continue
                for choice in ("yes","no"):
                    after = assess("paper-A",create(point[:i]+(choice,)+point[i+1:])).result
                    if before in ("ready_for_review","blocked"):
                        self.assertEqual(after,before)
                    count += 1
        self.assertEqual(count,810)

    def test_no_mix_or_reinterpret(self):
        good = create(("yes",)*5)
        for row in (list(good), good + good[:1], good[:-1] + (Card("paper-B","scenario","yes"),),
                    (Card("paper-A","secret","yes"),), (Card("paper-A","board",True),)):
            with self.assertRaises(ValueError):
                assess("paper-A",row)

if __name__ == "__main__":
    unittest.main()
