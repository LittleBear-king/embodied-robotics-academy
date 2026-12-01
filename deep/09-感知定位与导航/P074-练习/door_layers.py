"""Synthetic map-layer diagnosis; not a Nav2 planner or a safety check."""
from collections import deque
import sys
import unittest

DOMAIN = frozenset((x, y) for x in range(7) for y in range(5))
STATIC = frozenset({(3, 0), (3, 4)})
UNKNOWN = frozenset({(3, 2)})
START, GOAL = (0, 2), (6, 2)


def layers(cart=frozenset(), radius=0, static=STATIC):
    if radius < 0 or not (cart | static | UNKNOWN) <= DOMAIN:
        raise ValueError("outside teaching map")
    seed = static | cart
    halo = set()
    for x, y in DOMAIN - seed:
        if any(abs(x-u)+abs(y-v) <= radius for u, v in seed):
            halo.add((x, y))
    return {"static": static, "obstacle": cart, "halo": frozenset(halo), "unknown": UNKNOWN}


def reachable(model, allow_unknown=False):
    blocked = model["static"] | model["obstacle"] | model["halo"]
    blocked |= frozenset() if allow_unknown else model["unknown"]
    if START in blocked or GOAL in blocked:
        return False
    queue, seen = deque([START]), {START}
    while queue:
        x, y = queue.popleft()
        if (x, y) == GOAL:
            return True
        for p in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
            if p in DOMAIN and p not in seen and p not in blocked:
                queue.append(p)
                seen.add(p)
    return False


def door_trace(model):
    return {name: tuple(sorted(y for x, y in marks if x == 3)) for name, marks in model.items()}


class Test(unittest.TestCase):
    def test_static_three_openings_and_unknown_kept_separate(self):
        model = layers()
        self.assertEqual(door_trace(model), {"static": (0,4), "obstacle": (), "halo": (), "unknown": (2,)})
        self.assertTrue(reachable(model))

    def test_inflation_changes_geometric_grid_access_without_editing_static(self):
        model = layers(radius=1)
        self.assertEqual(door_trace(model), {"static": (0,4), "obstacle": (), "halo": (1,3), "unknown": (2,)})
        self.assertFalse(reachable(model))
        self.assertTrue(reachable(model, allow_unknown=True))
        self.assertEqual(STATIC, frozenset({(3,0), (3,4)}))

    def test_dynamic_can_close_narrower_door_even_without_halo(self):
        narrower = frozenset({(3,0), (3,1), (3,3), (3,4)})
        self.assertTrue(reachable(layers(static=narrower), allow_unknown=True))
        self.assertFalse(reachable(layers(cart=frozenset({(3,2)}), static=narrower), allow_unknown=True))

    def test_marked_cart_closes_relaxed_one_cell_passage_after_halo(self):
        cart = frozenset({(3,2)})
        model = layers(cart, radius=1)
        self.assertEqual(door_trace(model)["obstacle"], (2,))
        self.assertFalse(reachable(model, allow_unknown=True))
        self.assertTrue(reachable(layers(cart), allow_unknown=True))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        for title, model in (("static", layers()), ("plus-inflation", layers(radius=1)),
                             ("plus-cart", layers(frozenset({(3,2)}), radius=1))):
            print(title, door_trace(model), "strict:", reachable(model), "relaxed:", reachable(model, True))
