import unittest


class Ring:
    def __init__(self, capacity):
        if type(capacity) is not int or capacity <= 0:
            raise ValueError("positive integer capacity required")
        self.slots = [None] * capacity
        self.head = self.tail = self.count = 0

    def snapshot(self):
        return self.head, self.tail, self.count, tuple(self.slots)

    def put(self, payload):
        if type(payload) is not int:
            raise ValueError("synthetic integer payload required")
        if self.count == len(self.slots):
            return "full", None
        self.slots[self.tail] = payload
        self.tail = (self.tail + 1) % len(self.slots)
        self.count += 1
        return "accepted", None

    def get(self):
        if self.count == 0:
            return "empty", None
        result = self.slots[self.head]
        self.slots[self.head] = None
        self.head = (self.head + 1) % len(self.slots)
        self.count -= 1
        return "item", result


def replay(capacity, operations):
    q = Ring(capacity)
    out = []
    for op, value in operations:
        if op == "put":
            result = q.put(value)
        elif op == "get" and value is None:
            result = q.get()
        else:
            raise ValueError("unsupported operation")
        out.append((result, q.snapshot()))
    return out


class Tests(unittest.TestCase):
    def test_full_nonmutation(self):
        q = Ring(2)
        self.assertEqual(q.put(41), ("accepted", None))
        self.assertEqual(q.put(42), ("accepted", None))
        self.assertEqual(q.snapshot(), (0, 0, 2, (41, 42)))
        before = q.snapshot()
        self.assertEqual(q.put(43), ("full", None))
        self.assertEqual(q.snapshot(), before)
        self.assertEqual(q.get(), ("item", 41))
        self.assertEqual(q.put(43), ("accepted", None))
        self.assertEqual((q.get(), q.get()), (("item",42),("item",43)))

    def test_empty_nonmutation_and_zero(self):
        q=Ring(1)
        before=q.snapshot()
        self.assertEqual(q.get(),("empty",None))
        self.assertEqual(q.snapshot(),before)
        self.assertEqual(q.put(0),("accepted",None))
        self.assertEqual(q.snapshot()[:3],(0,0,1))
        self.assertEqual(q.get(),("item",0))
        self.assertEqual(q.snapshot(),before)

    def test_empty_after_nonzero_wrap_position(self):
        q=Ring(3)
        q.put(-1)
        self.assertEqual(q.get(),("item",-1))
        before=(1,1,0,(None,None,None))
        self.assertEqual(q.snapshot(),before)
        self.assertEqual(q.get(),("empty",None))
        self.assertEqual(q.get(),("empty",None))
        self.assertEqual(q.snapshot(),before)

    def test_reject_input(self):
        for n in (0,-1,True):
            with self.assertRaises(ValueError):
                Ring(n)
        q=Ring(2)
        before=q.snapshot()
        with self.assertRaises(ValueError):
            q.put(None)
        self.assertEqual(q.snapshot(),before)
        with self.assertRaises(ValueError):
            replay(2,[("get",0)])


if __name__=="__main__":
    unittest.main(verbosity=2)
