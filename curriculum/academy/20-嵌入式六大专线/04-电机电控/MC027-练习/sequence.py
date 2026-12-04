"""A fictional synchronous model; no hardware or external interfaces."""
from itertools import product
import unittest


def prerequisites(row):
    return all(x is True for x in row[:3])


def replay(rows):
    initialized = armed = previous_good = False
    out = []
    for logic, driver, released, init, arm, request in rows:
        valid = all(x is True for x in (logic, driver, released))
        if not valid:
            initialized = armed = False
        else:
            if initialized and arm is True:
                armed = True
            if previous_good and init is True:
                initialized = True
        out.append((initialized, armed, valid and armed and request is True))
        previous_good = valid
    return out


class Lab(unittest.TestCase):
    def test_gold(self):
        good = True, True, True
        rows = [
            (False, False, False, False, False, True),
            (True, False, True, True, True, True),
            (*good, True, False, True),
            (*good, True, True, True),
            (*good, False, False, True),
            (*good, False, True, True),
            (*good, False, False, False),
            (True, None, True, False, False, True),
            (*good, False, True, True),
            (*good, True, True, True),
            (*good, False, True, True),
        ]
        self.assertEqual(replay(rows), [
            (False,False,False), (False,False,False), (False,False,False),
            (True,False,False), (True,False,False), (True,True,True),
            (True,True,False), (False,False,False), (False,False,False),
            (True,False,False), (True,True,True),
        ])

    def test_precondition_sources(self):
        marked = [(True,True,True,False,False,True),
                  (True,True,True,True,False,True),
                  (True,True,True,False,True,True)]
        self.assertEqual(replay(marked)[-1], (True,True,True))
        for source, bad in product(range(3), (False, None)):
            changed = list(marked[-1])
            changed[source] = bad
            self.assertEqual(replay(marked + [tuple(changed), marked[-1]])[-2:],
                             [(False,False,False), (False,False,False)])
        self.assertEqual(replay(marked + [(True,True,True,False,False,None)])[-1],
                         (True,True,False))

    def test_epoch_oracle(self):
        good = True,True,True
        options = [(*good, a,b,True) for a,b in product((False, True), repeat=2)]
        options += [(True,None,True,True,True,True), (True,True,False,False,True,True)]
        n = 0
        for rows in product(options, repeat=5):
            expected = []
            for t, row in enumerate(rows):
                start = 1 + max((i for i in range(t+1) if not prerequisites(rows[i])), default=-1)
                init_at = next((j for j in range(start+1,t+1) if rows[j][3]), t+1)
                arm_at = next((j for j in range(init_at+1,t+1) if rows[j][4]), t+1)
                expected.append((init_at <= t, arm_at <= t, arm_at <= t and row[5] is True))
            self.assertEqual(replay(rows), expected)
            n += 1
        self.assertEqual(n, 7776)


if __name__ == "__main__":
    unittest.main()
